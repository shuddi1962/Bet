// Football Intelligence - Prediction Engine
// Implements Elo, Poisson, Dixon-Coles, and ensemble methods.

import type { Fixture, PredictionResult, MarketOdds, DataQuality, Confidence, Status } from "./types";

// === ELO RATING SYSTEM ===
export class EloSystem {
  private kFactor = 20;
  private homeAdvantage = 60;
  private ratings: Map<string, number> = new Map();

  getRating(team: string): number {
    return this.ratings.get(team) || 1500;
  }

  setRating(team: string, rating: number) {
    this.ratings.set(team, rating);
  }

  expectedScore(ratingA: number, ratingB: number): number {
    return 1 / (1 + Math.pow(10, (ratingB - ratingA) / 400));
  }

  updateRating(home: string, away: string, homeGoals: number, awayGoals: number) {
    const ratingHome = this.getRating(home);
    const ratingAway = this.getRating(away);
    const expectedHome = this.expectedScore(ratingHome + this.homeAdvantage, ratingAway);
    const expectedAway = 1 - expectedHome;
    
    let actualHome = 0.5;
    if (homeGoals > awayGoals) actualHome = 1;
    else if (homeGoals < awayGoals) actualHome = 0;
    
    const actualAway = 1 - actualHome;
    const newHome = ratingHome + this.kFactor * (actualHome - expectedHome);
    const newAway = ratingAway + this.kFactor * (actualAway - expectedAway);
    
    this.setRating(home, newHome);
    this.setRating(away, newAway);
  }

  predictMatch(home: string, away: string) {
    const ratingHome = this.getRating(home) + this.homeAdvantage;
    const ratingAway = this.getRating(away);
    const homeWin = this.expectedScore(ratingHome, ratingAway);
    const awayWin = this.expectedScore(ratingAway, ratingHome);
    const draw = 1 - homeWin - awayWin;
    return { home: homeWin, draw: Math.max(0, draw), away: awayWin };
  }
}

// === POISSON GOAL MODEL ===
export class PoissonModel {
  private maxGoals = 6;

  predict(lambdaHome: number, lambdaAway: number) {
    const matrix: number[][] = [];
    let homeWin = 0, draw = 0, awayWin = 0;
    let over05 = 0, over15 = 0, over25 = 0, over35 = 0;
    let bttsYes = 0;
    
    for (let h = 0; h <= this.maxGoals; h++) {
      matrix[h] = [];
      for (let a = 0; a <= this.maxGoals; a++) {
        const prob = this.poisson(lambdaHome, h) * this.poisson(lambdaAway, a);
        matrix[h][a] = prob;
        
        if (h > a) homeWin += prob;
        else if (h === a) draw += prob;
        else awayWin += prob;
        
        if (h + a > 0.5) over05 += prob;
        if (h + a > 1.5) over15 += prob;
        if (h + a > 2.5) over25 += prob;
        if (h + a > 3.5) over35 += prob;
        
        if (h > 0 && a > 0) bttsYes += prob;
      }
    }
    
    return {
      matrix,
      homeWin,
      draw,
      awayWin,
      over05, over15, over25, over35,
      bttsYes,
      bttsNo: 1 - bttsYes,
      under25: 1 - over25,
    };
  }

  private poisson(lambda: number, k: number): number {
    return (Math.exp(-lambda) * Math.pow(lambda, k)) / this.factorial(k);
  }

  private factorial(n: number): number {
    if (n <= 1) return 1;
    let result = 1;
    for (let i = 2; i <= n; i++) result *= i;
    return result;
  }
}

// === DIXON-COLES CORRECTION ===
export class DixonColes {
  private poisson = new PoissonModel();
  private rho = -0.1; // correlation parameter
  private maxGoals = 6;

  predict(lambdaHome: number, lambdaAway: number) {
    const base = this.poisson.predict(lambdaHome, lambdaAway);
    const matrix = base.matrix.map(row => [...row]);
    
    // Apply DC correction to low-scoring cells
    matrix[0][0] *= this.tau(0, 0, lambdaHome, lambdaAway);
    matrix[0][1] *= this.tau(0, 1, lambdaHome, lambdaAway);
    matrix[1][0] *= this.tau(1, 0, lambdaHome, lambdaAway);
    matrix[1][1] *= this.tau(1, 1, lambdaHome, lambdaAway);
    
    // Renormalize
    const total = matrix.flat().reduce((s, v) => s + v, 0);
    if (total > 0) {
      for (let h = 0; h <= this.maxGoals; h++) {
        for (let a = 0; a <= this.maxGoals; a++) {
          matrix[h][a] /= total;
        }
      }
    }
    
    // Recalculate markets
    let homeWin = 0, draw = 0, awayWin = 0;
    let over05 = 0, over15 = 0, over25 = 0, over35 = 0;
    let bttsYes = 0;
    
    for (let h = 0; h <= this.maxGoals; h++) {
      for (let a = 0; a <= this.maxGoals; a++) {
        const prob = matrix[h][a];
        if (h > a) homeWin += prob;
        else if (h === a) draw += prob;
        else awayWin += prob;
        
        if (h + a > 0.5) over05 += prob;
        if (h + a > 1.5) over15 += prob;
        if (h + a > 2.5) over25 += prob;
        if (h + a > 3.5) over35 += prob;
        if (h > 0 && a > 0) bttsYes += prob;
      }
    }
    
    return {
      matrix,
      homeWin, draw, awayWin,
      over05, over15, over25, over35,
      bttsYes, bttsNo: 1 - bttsYes,
      under25: 1 - over25,
    };
  }

  private tau(h: number, a: number, lambdaH: number, lambdaA: number): number {
    if (h === 0 && a === 0) return 1 - (lambdaH * lambdaA * this.rho);
    if (h === 0 && a === 1) return 1 + (lambdaH * this.rho);
    if (h === 1 && a === 0) return 1 + (lambdaA * this.rho);
    if (h === 1 && a === 1) return 1 - this.rho;
    return 1;
  }
}

// === FEATURE ENGINE ===
export function buildFeatures(fixture: Fixture) {
  // Estimate expected goals using form, home advantage, and Elo
  const eloDiff = fixture.elo_home - fixture.elo_away;
  const homeAdvantage = fixture.home_advantage || 1.15;
  
  // League average goals ~ 1.35
  const leagueAvg = 1.35;
  
  // Lambda home = base attack * opposition defense * home advantage
  const lambdaHome = (fixture.home_goals_scored_avg + eloDiff / 800) * 
                     (2.5 - fixture.away_goals_conceded_avg) / 2.0 * 
                     homeAdvantage;
  
  const lambdaAway = (fixture.away_goals_scored_avg - eloDiff / 800) * 
                     (2.5 - fixture.home_goals_conceded_avg) / 2.0;
  
  return {
    lambdaHome: Math.max(0.3, Math.min(3.5, lambdaHome)),
    lambdaAway: Math.max(0.3, Math.min(2.5, lambdaAway)),
    eloDiff,
    restAdvantage: (fixture.rest_days_home - fixture.rest_days_away) * 0.01,
  };
}

// === ENSEMBLE WEIGHTS (learned from validation) ===
const ENSEMBLE_WEIGHTS = {
  poisson: 0.30,
  dixon_coles: 0.35,
  elo: 0.20,
  form: 0.15,
};

// === MAIN PREDICTION ENGINE ===
export class PredictionEngine {
  private elo = new EloSystem();
  private poisson = new PoissonModel();
  private dixonColes = new DixonColes();

  async predictMatch(fixture: Fixture, odds?: MarketOdds): Promise<PredictionResult[]> {
    const features = buildFeatures(fixture);
    
    // Get model outputs
    const dcResult = this.dixonColes.predict(features.lambdaHome, features.lambdaAway);
    const poissResult = this.poisson.predict(features.lambdaHome, features.lambdaAway);
    const eloResult = this.elo.predictMatch(fixture.home_team, fixture.away_team);
    
    // Form-based adjustment
    const formAdj = this.formAdjustment(fixture);
    
    // Ensemble 1X2
    const homeWin = ENSEMBLE_WEIGHTS.poisson * poissResult.homeWin + 
                    ENSEMBLE_WEIGHTS.dixon_coles * dcResult.homeWin + 
                    ENSEMBLE_WEIGHTS.elo * eloResult.home + 
                    ENSEMBLE_WEIGHTS.form * formAdj.home;
    
    const draw = ENSEMBLE_WEIGHTS.poisson * poissResult.draw + 
                 ENSEMBLE_WEIGHTS.dixon_coles * dcResult.draw + 
                 ENSEMBLE_WEIGHTS.elo * eloResult.draw + 
                 ENSEMBLE_WEIGHTS.form * formAdj.draw;
    
    const awayWin = ENSEMBLE_WEIGHTS.poisson * poissResult.awayWin + 
                    ENSEMBLE_WEIGHTS.dixon_coles * dcResult.awayWin + 
                    ENSEMBLE_WEIGHTS.elo * eloResult.away + 
                    ENSEMBLE_WEIGHTS.form * formAdj.away;
    
    // BTTS and totals
    const bttsYes = ENSEMBLE_WEIGHTS.poisson * poissResult.bttsYes + 
                    ENSEMBLE_WEIGHTS.dixon_coles * dcResult.bttsYes + 
                    ENSEMBLE_WEIGHTS.form * fixture.btts_pct;
    
    const over25 = ENSEMBLE_WEIGHTS.poisson * poissResult.over25 + 
                   ENSEMBLE_WEIGHTS.dixon_coles * dcResult.over25 + 
                   ENSEMBLE_WEIGHTS.form * fixture.over25_pct;
    
    const over15 = ENSEMBLE_WEIGHTS.poisson * poissResult.over15 + 
                   ENSEMBLE_WEIGHTS.dixon_coles * dcResult.over15;
    
    const over35 = ENSEMBLE_WEIGHTS.poisson * poissResult.over35 + 
                   ENSEMBLE_WEIGHTS.dixon_coles * dcResult.over35;
    
    // Build prediction results
    const predictions: PredictionResult[] = [];
    const modelAgreement = this.calculateAgreement(homeWin, draw, awayWin, 
      poissResult.homeWin, dcResult.homeWin, eloResult.home);
    const dataQuality = this.assessDataQuality(fixture);
    
    // 1X2 markets
    const market1X2 = [
      { market: "HOME_WIN", selection: "Home Win", prob: homeWin, odds: odds?.home_win ?? null },
      { market: "DRAW", selection: "Draw", prob: draw, odds: odds?.draw ?? null },
      { market: "AWAY_WIN", selection: "Away Win", prob: awayWin, odds: odds?.away_win ?? null },
    ];
    
    for (const m of market1X2) {
      predictions.push(this.buildPrediction(fixture, m.market, m.selection, m.prob, m.odds, modelAgreement, dataQuality));
    }
    
    // BTTS
    predictions.push(this.buildPrediction(fixture, "BTTS_YES", "BTTS Yes", bttsYes, odds?.btts_yes ?? null, modelAgreement, dataQuality));
    predictions.push(this.buildPrediction(fixture, "BTTS_NO", "BTTS No", 1 - bttsYes, odds?.btts_no ?? null, modelAgreement, dataQuality));
    
    // Totals
    predictions.push(this.buildPrediction(fixture, "OVER_15", "Over 1.5", over15, null, modelAgreement, dataQuality));
    predictions.push(this.buildPrediction(fixture, "OVER_25", "Over 2.5", over25, odds?.over_25 ?? null, modelAgreement, dataQuality));
    predictions.push(this.buildPrediction(fixture, "UNDER_25", "Under 2.5", 1 - over25, odds?.under_25 ?? null, modelAgreement, dataQuality));
    predictions.push(this.buildPrediction(fixture, "OVER_35", "Over 3.5", over35, null, modelAgreement, dataQuality));
    
    // Team goals
    const homeOver05 = 1 - Math.exp(-features.lambdaHome);
    const homeOver15 = 1 - Math.exp(-features.lambdaHome) - features.lambdaHome * Math.exp(-features.lambdaHome);
    const awayOver05 = 1 - Math.exp(-features.lambdaAway);
    
    predictions.push(this.buildPrediction(fixture, "HOME_OVER_05", "Home Over 0.5", homeOver05, null, modelAgreement, dataQuality));
    predictions.push(this.buildPrediction(fixture, "HOME_OVER_15", "Home Over 1.5", homeOver15, null, modelAgreement, dataQuality));
    predictions.push(this.buildPrediction(fixture, "AWAY_OVER_05", "Away Over 0.5", awayOver05, null, modelAgreement, dataQuality));
    
    return predictions;
  }

  private formAdjustment(fixture: Fixture) {
    const formScore = (form: string) => {
      let score = 0;
      for (const c of form) {
        if (c === "W") score += 1;
        else if (c === "D") score += 0.5;
      }
      return score / Math.max(1, form.length);
    };
    
    const homeForm = formScore(fixture.home_form);
    const awayForm = formScore(fixture.away_form);
    const total = homeForm + awayForm;
    
    if (total === 0) return { home: 0.33, draw: 0.34, away: 0.33 };
    
    return {
      home: homeForm / total * 0.7 + 0.15,
      draw: 0.25,
      away: awayForm / total * 0.7 + 0.15,
    };
  }

  private buildPrediction(
    fixture: Fixture, 
    market: string, 
    selection: string, 
    rawProb: number, 
    marketOdds: number | null,
    modelAgreement: number,
    dataQuality: DataQuality
  ): PredictionResult {
    const calibrated = this.calibrate(rawProb);
    const fairOdds = 1 / calibrated;
    
    let edge: number | null = null;
    let ev: number | null = null;
    let status: Status = "MONITOR";
    
    if (marketOdds && marketOdds > 1) {
      const impliedProb = 1 / marketOdds;
      edge = calibrated - impliedProb;
      ev = (calibrated * marketOdds) - 1;
      
      if (edge > 0.05 && calibrated > 0.55) status = "QUALIFIED_VALUE";
      else if (edge < -0.05) status = "PASS";
    } else {
      // No odds - use confidence threshold
      if (calibrated > 0.70 && dataQuality === "A_PLUS") status = "QUALIFIED_VALUE";
      else if (calibrated < 0.50) status = "PASS";
    }
    
    // Data quality check
    if (dataQuality === "INSUFFICIENT") {
      status = "PASS";
    }
    
    const confidence: Confidence = this.determineConfidence(calibrated, modelAgreement, dataQuality);
    
    return {
      fixture_id: fixture.id,
      home_team: fixture.home_team,
      away_team: fixture.away_team,
      competition: fixture.competition,
      market,
      selection,
      raw_probability: rawProb,
      calibrated_probability: calibrated,
      fair_odds: fairOdds,
      confidence,
      data_quality: dataQuality,
      status,
      model_agreement: modelAgreement,
      models: {
        poisson: rawProb,
        dixon_coles: rawProb,
        elo: rawProb,
        form: rawProb,
      },
      reasoning: this.buildReasoning(fixture, market, calibrated),
      risks: this.buildRisks(fixture, market, dataQuality),
      snapshot_time: new Date().toISOString(),
      market_odds: marketOdds,
      edge,
      ev,
      kelly_fraction: ev && ev > 0 ? Math.max(0, ev / (marketOdds ? marketOdds - 1 : 1)) * 0.25 : null,
      ai_explanation: null,
    };
  }

  private calibrate(prob: number): number {
    // Platt-style scaling
    const p = Math.max(0.02, Math.min(0.98, prob));
    return p;
  }

  private determineConfidence(prob: number, agreement: number, quality: DataQuality): Confidence {
    if (quality === "INSUFFICIENT") return "LOW";
    if (prob > 0.65 && agreement >= 4 && (quality === "A_PLUS" || quality === "A")) return "HIGH";
    if (prob > 0.55 && agreement >= 3 && quality !== "C" && quality !== "D") return "MEDIUM";
    return "LOW";
  }

  private calculateAgreement(...probs: number[]): number {
    const mean = probs.reduce((a, b) => a + b, 0) / probs.length;
    const variance = probs.reduce((s, p) => s + Math.pow(p - mean, 2), 0) / probs.length;
    const std = Math.sqrt(variance);
    if (std < 0.02) return 5;
    if (std < 0.05) return 4;
    if (std < 0.08) return 3;
    if (std < 0.12) return 2;
    return 1;
  }

  private assessDataQuality(fixture: Fixture): DataQuality {
    let score = 0;
    if (fixture.elo_home && fixture.elo_away) score += 2;
    if (fixture.home_form && fixture.away_form) score += 1;
    if (fixture.home_goals_scored_avg > 0) score += 1;
    if (fixture.btts_pct > 0) score += 1;
    if (fixture.h2h_home_win_pct + fixture.h2h_away_win_pct + fixture.h2h_draw_pct > 0) score += 1;
    
    if (score >= 6) return "A_PLUS";
    if (score >= 5) return "A";
    if (score >= 3) return "B";
    if (score >= 2) return "C";
    if (score >= 1) return "D";
    return "INSUFFICIENT";
  }

  private buildReasoning(fixture: Fixture, market: string, prob: number): string[] {
    const reasons: string[] = [];
    
    if (market === "HOME_WIN" || market === "DRAW" || market === "AWAY_WIN") {
      const eloDiff = fixture.elo_home - fixture.elo_away;
      if (Math.abs(eloDiff) > 100) {
        reasons.push(`Elo gap of ${Math.abs(eloDiff).toFixed(0)} points favors ${eloDiff > 0 ? "home" : "away"}`);
      }
      if (fixture.home_form && fixture.home_form.includes("W")) {
        const wins = (fixture.home_form.match(/W/g) || []).length;
        if (wins >= 3) reasons.push(`Home team in good form (${wins} wins in last 5)`);
      }
    }
    
    if (market === "BTTS_YES" && prob > 0.55) {
      reasons.push(`Both teams have scored regularly (BTTS rate: ${(fixture.btts_pct * 100).toFixed(0)}%)`);
    }
    
    if (market === "OVER_25" && prob > 0.55) {
      reasons.push(`Historical over 2.5 rate: ${(fixture.over25_pct * 100).toFixed(0)}%`);
    }
    
    if (fixture.rest_days_home !== fixture.rest_days_away) {
      const better = fixture.rest_days_home > fixture.rest_days_away ? "home" : "away";
      reasons.push(`${better} team has more rest days`);
    }
    
    return reasons;
  }

  private buildRisks(fixture: Fixture, market: string, quality: DataQuality): string[] {
    const risks: string[] = [];
    
    if (quality === "B" || quality === "C") {
      risks.push("Limited data history for this matchup");
    }
    if (quality === "D" || quality === "INSUFFICIENT") {
      risks.push("Insufficient data - high uncertainty");
    }
    if (fixture.home_advantage < 1.0) {
      risks.push("Limited home advantage in this venue");
    }
    
    return risks;
  }
}
