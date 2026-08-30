# 04 - Prediction Engine Specification

## Document Info
- **Version**: 1.0
- **Date**: 2026-08-29
- **Status**: APPROVED
- **Last Updated**: 2026-08-29

---

## 1. Prediction Engine Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         PREDICTION PIPELINE                                  │
│                                                                              │
│  INPUT                           PROCESSING                    OUTPUT         │
│  ─────                           ───────────                    ──────        │
│                                                                              │
│  Fixture ──────────────────────▶ Fixture Identity ─────────────▶ Canonical  │
│  History  ─────────────────────▶ Feature Engine ───────────────▶ Features   │
│  Odds     ─────────────────────▶ Odds Processor ───────────────▶ Implied    │
│  Lineups  ─────────────────────▶ Lineup Shock Detector ────────▶ Impact      │
│  Events   ─────────────────────▶ Intelligence Processor ───────▶ Events      │
│                                                                              │
│         ┌────────────────────────────────────────────────────┐                │
│         │                  MODEL ENSEMBLE                   │                │
│         │                                                     │                │
│         │  ┌──────────┐  ┌──────────┐  ┌──────────────┐    │                │
│         │  │   ELO    │  │ POISSON  │  │ DIXON-COLES  │    │                │
│         │  └────┬─────┘  └────┬─────┘  └──────┬───────┘    │                │
│         │       │             │               │              │                │
│         │       └─────────────┼───────────────┘              │                │
│         │                     ▼                              │                │
│         │              ┌────────────┐                         │                │
│         │              │  XGBoost  │                         │                │
│         │              └─────┬─────┘                         │                │
│         │                    │                               │                │
│         │              ┌─────┴─────┐                         │                │
│         │              │ LightGBM  │                         │                │
│         │              └─────┬─────┘                         │                │
│         │                    │                               │                │
│         │                    ▼                               │                │
│         │           ┌────────────────┐                       │                │
│         │           │  Disagreement  │                       │                │
│         │           │   Detector     │                       │                │
│         │           └────────┬───────┘                       │                │
│         │                    │                               │                │
│         │                    ▼                               │                │
│         │           ┌────────────────┐                       │                │
│         │           │  Calibration   │                       │                │
│         │           │   Engine       │                       │                │
│         │           └────────┬───────┘                       │                │
│         │                    │                               │                │
│         │                    ▼                               │                │
│         │           ┌────────────────┐                       │                │
│         │           │   Value        │                       │                │
│         │           │   Engine       │                       │                │
│         │           └────────┬───────┘                       │                │
│         │                    │                               │                │
│         └────────────────────┼───────────────────────────────┘                │
│                              ▼                                              │
│                    ┌─────────────────┐                                       │
│                    │  PREDICTION     │                                       │
│                    │  SNAPSHOTS      │                                       │
│                    └─────────────────┘                                       │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Baseline Models

### 2.1 Elo Rating System

**Purpose**: Team strength estimation with home advantage

**Configuration:**
```python
{
    "initial_rating": 1500,
    "k_factor": 32,
    "home_advantage": 100,
    "draw_margin": 0.5,
    "min_games_for_rating": 3
}
```

**Features:**
- Overall Elo rating
- Home Elo rating
- Away Elo rating
- Recent form (last 5, 10 games)
- Goals scored/conceded rolling averages
- Home/away specific form

**Prediction Output:**
```python
{
    "home_win": 0.45,
    "draw": 0.27,
    "away_win": 0.28,
    "home_elo": 1623,
    "away_elo": 1548,
    "expected_goals_home": 1.52,
    "expected_goals_away": 1.21
}
```

---

### 2.2 Poisson Goal Model

**Purpose**: Goals-based probability estimation

**Configuration:**
```python
{
    "home_advantage": 0.25,
    "max_goals": 8,
    "adjustment_method": "root_mean_square"
}
```

**Features:**
- Team attack strength
- Team defense strength
- League average goals
- Home advantage multiplier
- Recent xG performance

**Prediction Output:**
```python
{
    "home_win": 0.47,
    "draw": 0.26,
    "away_win": 0.27,
    "home_expected_goals": 1.68,
    "away_expected_goals": 1.19,
    "correct_score_probs": {
        "1-0": 0.12,
        "2-0": 0.10,
        "1-1": 0.09,
        ...
    },
    "btts_yes": 0.58,
    "over_2_5": 0.56
}
```

---

### 2.3 Dixon-Coles Model

**Purpose**: Improved goal modeling with 1-0/0-1 adjustment

**Configuration:**
```python
{
    "rho": -0.15,  # Correlation adjustment
    "time_weighting": true,
    "discount_factor": 0.9
}
```

**Features:**
- Same as Poisson
- Additional 1-0/0-1 correlation adjustment
- Time-weighted recent matches
- Small-sample correction

---

## 3. Machine Learning Models

### 3.1 XGBoost Model

**Purpose**: Non-linear feature interaction learning

**Configuration:**
```python
{
    "n_estimators": 500,
    "max_depth": 6,
    "learning_rate": 0.05,
    "subsample": 0.8,
    "colsample_bytree": 0.8,
    "min_child_weight": 3,
    "reg_alpha": 0.1,
    "reg_lambda": 1.0,
    "objective": "binary:logistic",
    "eval_metric": "logloss"
}
```

**Features Used:**
- All baseline model outputs
- Team form features
- Head-to-head history
- League strength differentials
- Rest days
- Seasonal trends

---

### 3.2 LightGBM Model

**Purpose**: Fast gradient boosting alternative

**Configuration:**
```python
{
    "n_estimators": 500,
    "max_depth": 8,
    "learning_rate": 0.05,
    "num_leaves": 31,
    "min_child_samples": 20,
    "subsample": 0.8,
    "colsample_bytree": 0.8,
    "reg_alpha": 0.1,
    "reg_lambda": 1.0,
    "objective": "binary"
}
```

---

## 4. Ensemble Strategy

### 4.1 Weighted Ensemble

```python
class EnsembleModel:
    weights = {
        "poisson": 0.20,
        "dixon_coles": 0.15,
        "elo": 0.15,
        "xgboost": 0.25,
        "lightgbm": 0.25
    }

    def predict(self, fixture, features):
        predictions = {}
        for model_name, model in self.models.items():
            predictions[model_name] = model.predict(fixture, features)

        # Weighted average
        ensemble_pred = sum(
            w * predictions[name]
            for name, w in self.weights.items()
        )

        return ensemble_pred
```

### 4.2 Weight Optimization

Weights are optimized using:
1. Validation set performance
2. Brier score minimization
3. Calibration preservation
4. Walk-forward validation

---

## 5. Calibration Engine

### 5.1 Calibration Methods

**Isotonic Regression:**
```python
from sklearn.isotonic import IsotonicRegression

def calibrate_isotonic(probabilities, outcomes):
    calibrator = IsotonicRegression(out_of_bounds='clip')
    calibrator.fit(probabilities, outcomes)
    return calibrator.predict
```

**Platt Scaling:**
```python
from sklearn.linear_model import LogisticRegression

def calibrate_platt(probabilities, outcomes):
    calibrator = LogisticRegression()
    calibrator.fit(probabilities.reshape(-1, 1), outcomes)
    return calibrator.predict_proba
```

**Beta Calibration:**
```python
# For well-calibrated probabilities
def calibrate_beta(probabilities, outcomes):
    # Uses beta distribution parameters
    pass
```

### 5.2 Calibration Evaluation

Metrics:
- **Expected Calibration Error (ECE)**
- **Maximum Calibration Error (MCE)**
- **Reliability Diagram**
- **Brier Score**
- **Log Loss**

---

## 6. Disagreement Detector

### 6.1 Detection Logic

```python
def detect_disagreement(model_predictions: Dict[str, float]) -> dict:
    """
    Detect when models significantly disagree.
    """
    probs = list(model_predictions.values())
    std_dev = np.std(probs)
    range_val = max(probs) - min(probs)

    # Significant disagreement thresholds
    disagreement = {
        "std_dev": std_dev,
        "range": range_val,
        "max_diff": range_val,
        "detected": std_dev > 0.08 or range_val > 0.20,
        "severity": "high" if range_val > 0.25 else "medium" if range_val > 0.15 else "low",
        "recommendation": get_recommendation(range_val)
    }

    return disagreement


def get_recommendation(range_val: float) -> str:
    if range_val > 0.30:
        return "PASS - Significant model disagreement"
    elif range_val > 0.20:
        return "REDUCE CONFIDENCE - Moderate disagreement"
    elif range_val > 0.15:
        return "REVIEW - Some disagreement, verify data"
    else:
        return "PROCEED - Models aligned"
```

### 6.2 Output

```python
{
    "disagreement_detected": True,
    "severity": "medium",
    "max_diff": 0.18,
    "std_dev": 0.06,
    "model_predictions": {
        "poisson": 0.62,
        "dixon_coles": 0.58,
        "elo": 0.65,
        "xgboost": 0.72,
        "lightgbm": 0.70
    },
    "recommendation": "REVIEW - Moderate disagreement"
}
```

---

## 7. Lineup Shock Detector

### 7.1 Detection Logic

```python
def detect_lineup_shock(
    pre_lineup_prediction: float,
    confirmed_lineup: dict,
    expected_lineup: dict,
    team_importance: dict
) -> dict:
    """
    Detect significant probability changes due to lineup confirmation.
    """
    # Calculate missing player impact
    missing_impact = 0.0
    for player, importance in team_importance.items():
        if player not in confirmed_lineup:
            missing_impact += importance * 0.01  # Percentage points per importance

    # Calculate new probability
    adjusted_prob = pre_lineup_prediction - missing_impact

    # Shock detection
    probability_change = abs(pre_lineup_prediction - adjusted_prob)
    shock_detected = probability_change > 0.05  # 5% threshold

    return {
        "shock_detected": shock_detected,
        "probability_change": round(probability_change * 100, 1),
        "pre_lineup_probability": pre_lineup_prediction,
        "adjusted_probability": adjusted_prob,
        "missing_players": [p for p in expected_lineup if p not in confirmed_lineup],
        "total_importance_lost": missing_impact * 100,
        "recommendation": get_lineup_recommendation(shock_detected, probability_change)
    }


def get_lineup_recommendation(shock_detected: bool, change: float) -> str:
    if not shock_detected:
        return "LINEUP CONFIRMED - Minor impact"
    elif change > 0.15:
        return "SIGNIFICANT SHOCK - Recalculate with caution"
    elif change > 0.10:
        return "MODERATE SHOCK - Review recommendation"
    else:
        return "MINOR SHOCK - Adjust confidence"
```

---

## 8. Value Engine

### 8.1 Value Calculation

```python
def calculate_value(
    model_probability: float,
    available_odds: float,
    min_edge: float = 5.0,
    margin: float = 0.05
) -> dict:
    """
    Calculate value bet metrics.
    """
    # Remove bookmaker margin to get fair implied probability
    fair_implied = model_probability  # Model's true probability

    # Market's implied probability
    market_implied = 1 / available_odds

    # Edge in percentage points
    edge = (model_probability - market_implied) * 100

    # Expected value
    ev = model_probability * available_odds - 1

    # Fair odds
    fair_odds = 1 / model_probability

    return {
        "has_value": edge >= min_edge,
        "edge_percentage": round(edge, 2),
        "expected_value": round(ev, 4),
        "fair_odds": round(fair_odds, 2),
        "market_odds": available_odds,
        "market_implied_prob": round(market_implied * 100, 1),
        "recommendation": get_value_recommendation(edge, ev)
    }


def get_value_recommendation(edge: float, ev: float) -> str:
    if edge >= 15:
        return "STRONG VALUE - Consider"
    elif edge >= 10:
        return "VALUE - Worth considering"
    elif edge >= 5:
        return "MARGINAL VALUE - Small edge"
    elif edge >= 0:
        return "NO VALUE - Odds not favorable"
    else:
        return "NEGATIVE VALUE - Avoid"
```

---

## 9. Confidence Calculation

### 9.1 Confidence Factors

```python
def calculate_confidence(
    data_quality: str,
    data_freshness: int,
    model_agreement: float,
    sample_size: int,
    league_tier: str
) -> dict:
    """
    Calculate prediction confidence based on multiple factors.
    """
    # Data quality score (0-100)
    quality_scores = {"a_plus": 100, "a": 85, "b": 70, "c": 50, "d": 30, "insufficient": 10}
    data_score = quality_scores.get(data_quality, 50)

    # Freshness score (0-100)
    freshness_score = max(0, 100 - (data_freshness / 60))  # Minutes to score

    # Model agreement score (0-100)
    agreement_score = (1 - model_agreement) * 100  # Lower disagreement = higher score

    # Sample size score (0-100)
    if sample_size >= 50:
        sample_score = 100
    elif sample_size >= 20:
        sample_score = 75
    elif sample_size >= 10:
        sample_score = 50
    elif sample_size >= 5:
        sample_score = 25
    else:
        sample_score = 10

    # League tier score (0-100)
    tier_scores = {"tier_1": 100, "tier_2": 80, "tier_3": 60, "tier_4": 40}
    tier_score = tier_scores.get(league_tier, 50)

    # Weighted combination
    weights = {
        "data_quality": 0.30,
        "freshness": 0.20,
        "agreement": 0.20,
        "sample_size": 0.15,
        "league_tier": 0.15
    }

    total_score = (
        weights["data_quality"] * data_score +
        weights["freshness"] * freshness_score +
        weights["agreement"] * agreement_score +
        weights["sample_size"] * sample_score +
        weights["league_tier"] * tier_score
    )

    # Convert to confidence level
    if total_score >= 85:
        level = "very_high"
    elif total_score >= 70:
        level = "high"
    elif total_score >= 55:
        level = "medium"
    elif total_score >= 40:
        level = "low"
    else:
        level = "very_low"

    return {
        "level": level,
        "score": round(total_score, 1),
        "breakdown": {
            "data_quality": data_score,
            "freshness": round(freshness_score, 1),
            "model_agreement": round(agreement_score, 1),
            "sample_size": sample_score,
            "league_tier": tier_score
        }
    }
```

---

## 10. Prediction Output Format

### 10.1 Complete Prediction Object

```python
{
    "prediction_id": "uuid",
    "fixture": {
        "id": 12345,
        "home_team": "Arsenal",
        "away_team": "Chelsea",
        "competition": "Premier League",
        "kickoff_utc": "2026-08-29T16:30:00Z"
    },

    "market": "match_winner",
    "selection": "home_win",

    "probability": {
        "raw": 0.68,
        "calibrated": 0.671,
        "fair_odds": 1.49,
        "implied_by_odds": 0.588
    },

    "confidence": {
        "level": "high",
        "score": 82.5,
        "breakdown": {
            "data_quality": "a",
            "data_freshness_score": 94,
            "model_agreement_score": 78,
            "sample_size": 120,
            "league_tier": "tier_1"
        }
    },

    "value": {
        "has_value": True,
        "edge_percentage": 8.3,
        "expected_value": 0.074,
        "market_odds": 1.70
    },

    "models": {
        "poisson": {"prob": 0.65, "weight": 0.20},
        "dixon_coles": {"prob": 0.67, "weight": 0.15},
        "elo": {"prob": 0.68, "weight": 0.15},
        "xgboost": {"prob": 0.71, "weight": 0.25},
        "lightgbm": {"prob": 0.69, "weight": 0.25}
    },

    "disagreement": {
        "detected": False,
        "max_diff": 0.06,
        "severity": "low"
    },

    "lineup_shock": {
        "detected": False,
        "probability_change": 0
    },

    "versioning": {
        "model_version": "ensemble_v1.4.2",
        "feature_set": "features_v1.3",
        "calibration_method": "isotonic_v2"
    },

    "audit": {
        "data_freshness_score": 94,
        "sample_size": 120,
        "generated_at": "2026-08-29T10:00:00Z",
        "snapshot_type": "t-6h"
    },

    "recommendation": "QUALIFIED VALUE"
}
```

---

## 11. Document History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-08-29 | System | Initial specification |

---

## 12. Related Documents

- [01-MASTER-ARCHITECTURE.md](01-MASTER-ARCHITECTURE.md)
- [05-Market-Specification.md](05-Market-Specification.md)
- [08-Backtesting-Spec.md](08-Backtesting-Spec.md)
- [11-Model-Governance.md](11-Model-Governance.md)
