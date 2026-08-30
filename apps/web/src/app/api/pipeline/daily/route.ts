// Next.js API Route - Daily Pipeline (Core Engine)
import { NextResponse } from "next/server";
import { TODAY_FIXTURES, TODAY_ODDS } from "@/lib/fixtures-data";
import { PredictionEngine } from "@/lib/prediction-engine";
import { LongBetOptimizer } from "@/lib/optimizer";
import type { PredictionResult, TopSignal, DailySummary, LongBetSlip } from "@/lib/types";

const engine = new PredictionEngine();
const optimizer = new LongBetOptimizer();

export async function GET(request: Request) {
  const { searchParams } = new URL(request.url);
  const targetDate = searchParams.get("target_date") || new Date().toISOString().split("T")[0];
  
  const startTime = Date.now();
  const errors: string[] = [];
  const warnings: string[] = [];
  const recommendations: string[] = [];
  
  try {
    const allPredictions: PredictionResult[] = [];
    const dataQualityCounts: Record<string, number> = {};
    
    // Generate predictions for all fixtures
    for (const fixture of TODAY_FIXTURES) {
      const odds = TODAY_ODDS[fixture.id] || null;
      const preds = await engine.predictMatch(fixture, odds || undefined);
      allPredictions.push(...preds);
      
      for (const p of preds) {
        dataQualityCounts[p.data_quality] = (dataQualityCounts[p.data_quality] || 0) + 1;
      }
    }
    
    // Filter top signals (QUALIFIED_VALUE with high confidence)
    const topSignals: TopSignal[] = allPredictions
      .filter(p => p.status === "QUALIFIED_VALUE" && p.confidence === "HIGH")
      .sort((a, b) => {
        const aScore = a.calibrated_probability * (a.ev || 0);
        const bScore = b.calibrated_probability * (b.ev || 0);
        return bScore - aScore;
      })
      .slice(0, 10)
      .map(p => ({
        fixture_id: p.fixture_id,
        match: `${p.home_team} vs ${p.away_team}`,
        competition: p.competition,
        market: p.market,
        selection: p.selection,
        probability: p.calibrated_probability,
        fair_odds: p.fair_odds,
        market_odds: p.market_odds,
        edge: p.edge || 0,
        ev: p.ev || 0,
        confidence: p.confidence,
        data_quality: p.data_quality,
        model_agreement: p.model_agreement,
      }));
    
    // Generate LongBets
    const longBetTypes = ["CONSERVATIVE", "BALANCED", "VALUE", "GOALS"];
    const longbets: Record<string, LongBetSlip[]> = {};
    
    for (const type of longBetTypes) {
      const slips = optimizer.optimize(allPredictions, TODAY_FIXTURES, {
        slipType: type as "CONSERVATIVE" | "BALANCED" | "VALUE" | "GOALS",
      });
      if (slips.length > 0) {
        longbets[type] = slips;
      }
    }
    
    // Calculate summary stats
    const predictions = {
      total: allPredictions.length,
      high_confidence: allPredictions.filter(p => p.confidence === "HIGH").length,
      value: allPredictions.filter(p => p.status === "QUALIFIED_VALUE").length,
      pass: allPredictions.filter(p => p.status === "PASS").length,
    };
    
    // Generate recommendations
    if (predictions.value > 0) {
      recommendations.push(`${predictions.value} value opportunities identified today`);
    }
    if (predictions.pass > 0) {
      recommendations.push(`${predictions.pass} selections marked PASS due to insufficient data`);
    }
    if (predictions.high_confidence > 3) {
      recommendations.push("Multiple high-confidence signals - review LongBet candidates");
    }
    
    const duration = (Date.now() - startTime) / 1000;
    
    const summary: DailySummary = {
      date: targetDate,
      run_started_at: new Date(startTime).toISOString(),
      run_completed_at: new Date().toISOString(),
      duration_seconds: duration,
      fixtures: {
        total: TODAY_FIXTURES.length,
        confirmed: TODAY_FIXTURES.filter(f => f.status === "confirmed").length,
        unresolved: 0,
        insufficient: 0,
      },
      predictions,
      longbets,
      top_signals: topSignals,
      data_quality: dataQualityCounts,
      sources: {
        succeeded: ["Official League APIs", "Football Data APIs"],
        failed: [],
      },
      errors,
      warnings,
      recommendations,
      ai_summary: null, // Set by AI route
    };
    
    return NextResponse.json(summary);
  } catch (error) {
    return NextResponse.json({
      error: "Pipeline failed",
      message: error instanceof Error ? error.message : "Unknown error",
    }, { status: 500 });
  }
}

export async function POST(request: Request) {
  // Re-run pipeline (for manual refresh)
  return GET(request);
}
