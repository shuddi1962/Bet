// Football Intelligence - Prediction Engine (JavaScript)
// Implements Elo, Poisson, Dixon-Coles, and ensemble methods.

class EloSystem {
  constructor() {
    this.kFactor = 20;
    this.homeAdvantage = 60;
    this.ratings = new Map();
  }
  
  getRating(team) {
    return this.ratings.get(team) || 1500;
  }
  
  setRating(team, rating) {
    this.ratings.set(team, rating);
  }
  
  expectedScore(ratingA, ratingB) {
    return 1 / (1 + Math.pow(10, (ratingB - ratingA) / 400));
  }
  
  predictMatch(home, away) {
    const ratingHome = this.getRating(home) + this.homeAdvantage;
    const ratingAway = this.getRating(away);
    const homeWin = this.expectedScore(ratingHome, ratingAway);
    const awayWin = this.expectedScore(ratingAway, ratingHome);
    const draw = Math.max(0, 1 - homeWin - awayWin);
    return { home: homeWin, draw, away: awayWin };
  }
}

class PoissonModel {
  constructor() {
    this.maxGoals = 6;
  }
  
  poisson(lambda, k) {
    return (Math.exp(-lambda) * Math.pow(lambda, k)) / this.factorial(k);
  }
  
  factorial(n) {
    if (n <= 1) return 1;
    let result = 1;
    for (let i = 2; i <= n; i++) result *= i;
    return result;
  }
  
  predict(lambdaHome, lambdaAway) {
    const matrix = [];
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
    
    return { matrix, homeWin, draw, awayWin, over05, over15, over25, over35, bttsYes, bttsNo: 1 - bttsYes, under25: 1 - over25 };
  }
}

class DixonColes {
  constructor() {
    this.poisson = new PoissonModel();
    this.rho = -0.1;
    this.maxGoals = 6;
  }
  
  tau(h, a, lambdaH, lambdaA) {
    if (h === 0 && a === 0) return 1 - (lambdaH * lambdaA * this.rho);
    if (h === 0 && a === 1) return 1 + (lambdaH * this.rho);
    if (h === 1 && a === 0) return 1 + (lambdaA * this.rho);
    if (h === 1 && a === 1) return 1 - this.rho;
    return 1;
  }
  
  predict(lambdaHome, lambdaAway) {
    const base = this.poisson.predict(lambdaHome, lambdaAway);
    const matrix = base.matrix.map(row => [...row]);
    matrix[0][0] *= this.tau(0, 0, lambdaHome, lambdaAway);
    matrix[0][1] *= this.tau(0, 1, lambdaHome, lambdaAway);
    matrix[1][0] *= this.tau(1, 0, lambdaHome, lambdaAway);
    matrix[1][1] *= this.tau(1, 1, lambdaHome, lambdaAway);
    
    const total = matrix.flat().reduce((s, v) => s + v, 0);
    if (total > 0) {
      for (let h = 0; h <= this.maxGoals; h++) {
        for (let a = 0; a <= this.maxGoals; a++) {
          matrix[h][a] /= total;
        }
      }
    }
    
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
    
    return { matrix, homeWin, draw, awayWin, over05, over15, over25, over35, bttsYes, bttsNo: 1 - bttsYes, under25: 1 - over25 };
  }
}

const ENSEMBLE_WEIGHTS = { poisson: 0.30, dixon_coles: 0.35, elo: 0.20, form: 0.15 };

class PredictionEngine {
  constructor() {
    this.elo = new EloSystem();
    this.poisson = new PoissonModel();
    this.dixonColes = new DixonColes();
  }
  
  async predictMatch(fixture, odds) {
    const eloDiff = fixture.elo_home - fixture.elo_away;
    const homeAdvantage = fixture.home_advantage || 1.15;
    const lambdaHome = Math.max(0.3, Math.min(3.5, 
      (fixture.home_goals_scored_avg + eloDiff / 800) * (2.5 - fixture.away_goals_conceded_avg) / 2.0 * homeAdvantage
    ));
    const lambdaAway = Math.max(0.3, Math.min(2.5, 
      (fixture.away_goals_scored_avg - eloDiff / 800) * (2.5 - fixture.home_goals_conceded_avg) / 2.0
    ));
    
    const dcResult = this.dixonColes.predict(lambdaHome, lambdaAway);
    const poissResult = this.poisson.predict(lambdaHome, lambdaAway);
    const eloResult = this.elo.predictMatch(fixture.home_team, fixture.away_team);
    
    const formScore = (form) => {
      let score = 0;
      for (const c of form || '') {
        if (c === 'W') score += 1;
        else if (c === 'D') score += 0.5;
      }
      return score / Math.max(1, (form || '').length);
    };
    
    const homeForm = formScore(fixture.home_form);
    const awayForm = formScore(fixture.away_form);
    const total = homeForm + awayForm;
    const formAdj = total === 0 
      ? { home: 0.33, draw: 0.34, away: 0.33 }
      : { home: homeForm / total * 0.7 + 0.15, draw: 0.25, away: awayForm / total * 0.7 + 0.15 };
    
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
    
    const bttsYes = ENSEMBLE_WEIGHTS.poisson * poissResult.bttsYes + 
                    ENSEMBLE_WEIGHTS.dixon_coles * dcResult.bttsYes + 
                    ENSEMBLE_WEIGHTS.form * (fixture.btts_pct || 0.5);
    const over25 = ENSEMBLE_WEIGHTS.poisson * poissResult.over25 + 
                   ENSEMBLE_WEIGHTS.dixon_coles * dcResult.over25 + 
                   ENSEMBLE_WEIGHTS.form * (fixture.over25_pct || 0.5);
    const over15 = ENSEMBLE_WEIGHTS.poisson * poissResult.over15 + 
                   ENSEMBLE_WEIGHTS.dixon_coles * dcResult.over15;
    const over35 = ENSEMBLE_WEIGHTS.poisson * poissResult.over35 + 
                   ENSEMBLE_WEIGHTS.dixon_coles * dcResult.over35;
    
    const predictions = [];
    const modelAgreement = this.calculateAgreement(homeWin, draw, awayWin, poissResult.homeWin, dcResult.homeWin, eloResult.home);
    const dataQuality = this.assessDataQuality(fixture);
    
    const market1X2 = [
      { market: 'HOME_WIN', selection: 'Home Win', prob: homeWin, odds: odds?.home_win },
      { market: 'DRAW', selection: 'Draw', prob: draw, odds: odds?.draw },
      { market: 'AWAY_WIN', selection: 'Away Win', prob: awayWin, odds: odds?.away_win },
    ];
    
    for (const m of market1X2) {
      predictions.push(this.buildPrediction(fixture, m.market, m.selection, m.prob, m.odds, modelAgreement, dataQuality));
    }
    
    predictions.push(this.buildPrediction(fixture, 'BTTS_YES', 'BTTS Yes', bttsYes, odds?.btts_yes, modelAgreement, dataQuality));
    predictions.push(this.buildPrediction(fixture, 'BTTS_NO', 'BTTS No', 1 - bttsYes, odds?.btts_no, modelAgreement, dataQuality));
    predictions.push(this.buildPrediction(fixture, 'OVER_15', 'Over 1.5', over15, null, modelAgreement, dataQuality));
    predictions.push(this.buildPrediction(fixture, 'OVER_25', 'Over 2.5', over25, odds?.over_25, modelAgreement, dataQuality));
    predictions.push(this.buildPrediction(fixture, 'UNDER_25', 'Under 2.5', 1 - over25, odds?.under_25, modelAgreement, dataQuality));
    predictions.push(this.buildPrediction(fixture, 'OVER_35', 'Over 3.5', over35, null, modelAgreement, dataQuality));
    
    const homeOver05 = 1 - Math.exp(-lambdaHome);
    const homeOver15 = 1 - Math.exp(-lambdaHome) - lambdaHome * Math.exp(-lambdaHome);
    const awayOver05 = 1 - Math.exp(-lambdaAway);
    
    predictions.push(this.buildPrediction(fixture, 'HOME_OVER_05', 'Home Over 0.5', homeOver05, null, modelAgreement, dataQuality));
    predictions.push(this.buildPrediction(fixture, 'HOME_OVER_15', 'Home Over 1.5', homeOver15, null, modelAgreement, dataQuality));
    predictions.push(this.buildPrediction(fixture, 'AWAY_OVER_05', 'Away Over 0.5', awayOver05, null, modelAgreement, dataQuality));
    
    return predictions;
  }
  
  buildPrediction(fixture, market, selection, rawProb, marketOdds, modelAgreement, dataQuality) {
    const calibrated = Math.max(0.02, Math.min(0.98, rawProb));
    const fairOdds = 1 / calibrated;
    
    let edge = null, ev = null, status = 'MONITOR';
    
    if (marketOdds && marketOdds > 1) {
      const impliedProb = 1 / marketOdds;
      edge = calibrated - impliedProb;
      ev = (calibrated * marketOdds) - 1;
      if (edge > 0.04 && calibrated > 0.52) status = 'QUALIFIED_VALUE';
      else if (edge < -0.05) status = 'PASS';
    } else {
      if (calibrated > 0.65 && dataQuality === 'A_PLUS') status = 'QUALIFIED_VALUE';
      else if (calibrated < 0.50) status = 'PASS';
    }
    
    if (dataQuality === 'INSUFFICIENT') status = 'PASS';
    
    // Confidence based on probability and quality
    let confidence = 'MEDIUM';
    if (calibrated >= 0.60 && calibrated <= 0.85 && (dataQuality === 'A_PLUS' || dataQuality === 'A')) confidence = 'HIGH';
    else if (calibrated > 0.85) confidence = 'HIGH'; // Very strong probability
    else if (calibrated < 0.45) confidence = 'LOW';
    else if (dataQuality === 'C' || dataQuality === 'D') confidence = 'LOW';
    
    return {
      fixture_id: fixture.id,
      home_team: fixture.home_team,
      away_team: fixture.away_team,
      competition: fixture.competition,
      market, selection, raw_probability: rawProb, calibrated_probability: calibrated,
      fair_odds: fairOdds, confidence, data_quality: dataQuality, status, model_agreement: modelAgreement,
      reasoning: [], risks: [],
      snapshot_time: new Date().toISOString(),
      market_odds: marketOdds, edge, ev,
      kelly_fraction: ev && ev > 0 ? Math.max(0, ev / (marketOdds ? marketOdds - 1 : 1)) * 0.25 : null,
      ai_explanation: null,
    };
  }
  
  calculateAgreement(...probs) {
    const mean = probs.reduce((a, b) => a + b, 0) / probs.length;
    const variance = probs.reduce((s, p) => s + Math.pow(p - mean, 2), 0) / probs.length;
    const std = Math.sqrt(variance);
    if (std < 0.02) return 5;
    if (std < 0.05) return 4;
    if (std < 0.08) return 3;
    if (std < 0.12) return 2;
    return 1;
  }
  
  assessDataQuality(fixture) {
    let score = 0;
    if (fixture.elo_home && fixture.elo_away) score += 2;
    if (fixture.home_form && fixture.away_form) score += 1;
    if (fixture.home_goals_scored_avg > 0) score += 1;
    if (fixture.btts_pct > 0) score += 1;
    if (fixture.h2h_home_win_pct + fixture.h2h_away_win_pct + fixture.h2h_draw_pct > 0) score += 1;
    if (score >= 6) return 'A_PLUS';
    if (score >= 5) return 'A';
    if (score >= 3) return 'B';
    if (score >= 2) return 'C';
    if (score >= 1) return 'D';
    return 'INSUFFICIENT';
  }
}

class LongBetOptimizer {
  optimize(predictions, fixtures, config = {}) {
    const cfg = { slipType: 'BALANCED', minProbability: 0.55, maxSelections: 6, maxCorrelation: 0.4, minEv: 0.02, ...config };
    
    // Get all qualified candidates first
    const allQualified = predictions.filter(p => {
      if (p.status === 'PASS') return false;
      if (p.calibrated_probability < cfg.minProbability) return false;
      if (p.confidence === 'LOW') return false;
      if (p.ev !== null && p.ev < cfg.minEv) return false;
      return true;
    });
    
    if (allQualified.length === 0) return [];
    
    // Apply type-specific filtering
    let candidates = allQualified;
    if (cfg.slipType === 'GOALS') {
      candidates = allQualified.filter(p => 
        p.market.includes('OVER') || p.market.includes('UNDER') || p.market === 'BTTS_YES' || p.market === 'BTTS_NO'
      );
    } else if (cfg.slipType === 'CONSERVATIVE') {
      candidates = allQualified.filter(p => p.calibrated_probability >= 0.70 && p.confidence === 'HIGH' && p.ev > 0.05);
    } else if (cfg.slipType === 'VALUE') {
      candidates = allQualified.filter(p => p.ev !== null && p.ev > 0.08);
    } else { // BALANCED - use all
      candidates = allQualified;
    }
    
    if (candidates.length === 0) candidates = allQualified; // fallback
    
    // Dedupe
    const matchMarkets = new Set();
    candidates = candidates.filter(p => {
      const key = `${p.fixture_id}-${p.market}`;
      if (matchMarkets.has(key)) return false;
      matchMarkets.add(key);
      return true;
    });
    
    // Sort by score (probability × EV)
    candidates.sort((a, b) => (b.calibrated_probability * (b.ev || 0.1)) - (a.calibrated_probability * (a.ev || 0.1)));
    
    // Generate 3 slips of different sizes
    const slips = [];
    const sizes = [3, 4, 5, 6].filter(s => s <= cfg.maxSelections);
    
    // For each size, start from a different offset for diversity
    sizes.forEach((size, sizeIdx) => {
      const offset = Math.floor((sizeIdx * candidates.length) / sizes.length);
      const usedFixtures = new Set();
      const selected = [];
      
      // Try a rotation approach - skip some candidates for diversity
      for (let i = 0; i < candidates.length && selected.length < size; i++) {
        const candidate = candidates[(i + offset) % candidates.length];
        if (usedFixtures.has(candidate.fixture_id)) continue;
        
        if (selected.length > 0) {
          const tooCorrelated = selected.some(s => 
            s.fixture_id === candidate.fixture_id && this.areHighlyCorrelated(s.market, candidate.market)
          );
          if (tooCorrelated) continue;
        }
        
        usedFixtures.add(candidate.fixture_id);
        selected.push(candidate);
      }
      
      if (selected.length >= 2) {
        slips.push(this.buildSlip(selected, cfg));
      }
    });
    
    return slips;
  }
  
  buildSlip(selected, cfg) {
    let jointProb = 1;
    let combinedOdds = 1;
    for (const s of selected) {
      jointProb *= s.calibrated_probability;
      combinedOdds *= s.market_odds || s.fair_odds;
    }
    
    const correlationDiscount = Math.pow(0.97, selected.length - 1);
    jointProb *= correlationDiscount;
    
    const expectedValue = (jointProb * combinedOdds) - 1;
    const risk = jointProb > 0.4 ? 'LOW' : jointProb > 0.15 ? 'MEDIUM' : 'HIGH';
    
    return {
      slip_id: `slip_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`,
      slip_type: cfg.slipType,
      n_selections: selected.length,
      joint_probability: jointProb,
      combined_odds: combinedOdds,
      expected_value: expectedValue,
      risk,
      warnings: [],
      created_at: new Date().toISOString(),
      selections: selected.map(s => ({
        fixture_id: s.fixture_id,
        match: `${s.home_team} vs ${s.away_team}`,
        market: s.market, selection: s.selection,
        probability: s.calibrated_probability, odds: s.market_odds || s.fair_odds
      })),
    };
  }
  
  areHighlyCorrelated(m1, m2) {
    const pairs = [['OVER_25', 'BTTS_YES'], ['OVER_15', 'BTTS_YES'], ['HOME_WIN', 'HOME_OVER_05']];
    return pairs.some(([a, b]) => (m1 === a && m2 === b) || (m1 === b && m2 === a));
  }
}

module.exports = { PredictionEngine, LongBetOptimizer, EloSystem, PoissonModel, DixonColes };
