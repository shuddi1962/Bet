// Football Intelligence - LongBet Optimizer
// Combines predictions into correlated-aware accumulators.

import type { PredictionResult, LongBetSlip, Fixture } from "./types";

interface OptimizerConfig {
  slipType: "CONSERVATIVE" | "BALANCED" | "VALUE" | "GOALS" | "CORNERS" | "CARDS";
  minProbability: number;
  maxSelections: number;
  maxCorrelation: number;
  minEv: number;
}

const DEFAULT_CONFIG: OptimizerConfig = {
  slipType: "BALANCED",
  minProbability: 0.55,
  maxSelections: 6,
  maxCorrelation: 0.4,
  minEv: 0.02,
};

export class LongBetOptimizer {
  optimize(
    predictions: PredictionResult[],
    fixtures: Fixture[],
    config: Partial<OptimizerConfig> = {}
  ): LongBetSlip[] {
    const cfg = { ...DEFAULT_CONFIG, ...config };
    
    // Filter qualified candidates
    const candidates = predictions.filter(p => {
      if (p.status === "PASS") return false;
      if (p.calibrated_probability < cfg.minProbability) return false;
      if (p.confidence === "LOW") return false;
      if (p.ev !== null && p.ev < cfg.minEv) return false;
      return true;
    });
    
    if (candidates.length === 0) return [];
    
    // Type-specific filtering
    let filtered = candidates;
    if (cfg.slipType === "GOALS") {
      filtered = candidates.filter(p => 
        p.market.includes("OVER") || p.market.includes("UNDER") || p.market === "BTTS_YES" || p.market === "BTTS_NO"
      );
    } else if (cfg.slipType === "CONSERVATIVE") {
      filtered = candidates.filter(p => p.calibrated_probability >= 0.65 && p.confidence === "HIGH");
    } else if (cfg.slipType === "VALUE") {
      filtered = candidates.filter(p => p.ev !== null && p.ev > 0.05);
    }
    
    // Remove duplicate match selections
    const matchMarkets = new Set<string>();
    filtered = filtered.filter(p => {
      const key = `${p.fixture_id}-${p.market}`;
      if (matchMarkets.has(key)) return false;
      matchMarkets.add(key);
      return true;
    });
    
    // Sort by EV
    filtered.sort((a, b) => (b.ev || 0) - (a.ev || 0));
    
    // Build top slip using correlation check
    const slips: LongBetSlip[] = [];
    const top = this.buildGreedySlip(filtered, fixtures, cfg);
    if (top) slips.push(top);
    
    // Build alternative smaller slips
    for (const size of [3, 4, 5]) {
      if (cfg.maxSelections >= size && size !== top?.n_selections) {
        const alt = this.buildGreedySlip(filtered, fixtures, { ...cfg, maxSelections: size });
        if (alt) slips.push(alt);
      }
    }
    
    return slips;
  }

  private buildGreedySlip(
    candidates: PredictionResult[],
    fixtures: Fixture[],
    cfg: OptimizerConfig
  ): LongBetSlip | null {
    const usedFixtures = new Set<string>();
    const selected: PredictionResult[] = [];
    
    for (const candidate of candidates) {
      if (selected.length >= cfg.maxSelections) break;
      if (usedFixtures.has(candidate.fixture_id)) continue;
      
      // Correlation check - don't pair BTTS_YES with OVER_25 from same match (too correlated)
      if (selected.length > 0) {
        const tooCorrelated = selected.some(s => 
          s.fixture_id === candidate.fixture_id && this.areHighlyCorrelated(s.market, candidate.market)
        );
        if (tooCorrelated) continue;
      }
      
      usedFixtures.add(candidate.fixture_id);
      selected.push(candidate);
    }
    
    if (selected.length < 2) return null;
    
    // Calculate joint probability (with correlation discount)
    let jointProb = 1;
    let combinedOdds = 1;
    
    for (const s of selected) {
      jointProb *= s.calibrated_probability;
      combinedOdds *= s.market_odds || s.fair_odds;
    }
    
    // Apply correlation penalty (0.85 multiplier per correlated pair)
    const correlationDiscount = 0.97 ** (selected.length - 1);
    jointProb *= correlationDiscount;
    
    const expectedValue = (jointProb * combinedOdds) - 1;
    const risk = this.classifyRisk(selected.length, jointProb);
    
    const warnings: string[] = [];
    if (jointProb < 0.10) warnings.push("Joint probability below 10% - very high risk");
    if (selected.length > 5) warnings.push("Long slip - variance increases with selections");
    if (expectedValue < 0) warnings.push("Negative expected value");
    
    return {
      slip_id: `slip_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`,
      slip_type: cfg.slipType,
      n_selections: selected.length,
      joint_probability: jointProb,
      combined_odds: combinedOdds,
      expected_value: expectedValue,
      risk,
      warnings,
      created_at: new Date().toISOString(),
      selections: selected.map(s => ({
        fixture_id: s.fixture_id,
        match: `${s.home_team} vs ${s.away_team}`,
        market: s.market,
        selection: s.selection,
        probability: s.calibrated_probability,
        odds: s.market_odds || s.fair_odds,
      })),
    };
  }

  private areHighlyCorrelated(m1: string, m2: string): boolean {
    const correlatedPairs = [
      ["OVER_25", "BTTS_YES"],
      ["OVER_15", "BTTS_YES"],
      ["HOME_WIN", "HOME_OVER_05"],
    ];
    return correlatedPairs.some(([a, b]) => (m1 === a && m2 === b) || (m1 === b && m2 === a));
  }

  private classifyRisk(n: number, jointProb: number): "LOW" | "MEDIUM" | "HIGH" {
    if (jointProb > 0.4) return "LOW";
    if (jointProb > 0.15) return "MEDIUM";
    return "HIGH";
  }
}
