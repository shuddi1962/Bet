# 05 - Market Specification

## Document Info
- **Version**: 1.0
- **Date**: 2026-08-29
- **Status**: APPROVED

---

## 1. Market Categories

| Category | Markets | Reliability Target |
|----------|---------|-------------------|
| 1X2 | Match Winner, Draw No Bet, Asian Handicap | 90%+ |
| Goals | Over/Under, BTTS, Team Goals | 85%+ |
| Corners | Corners Over/Under | 75%+ |
| Cards | Cards Over/Under, Bookings | 70%+ |
| Shots | Shots, Shots on Target | 65%+ |
| Fouls | Fouls Over/Under | 60%+ |
| Other | Throw-ins, Offsides | 50%+ |

---

## 2. Market Definitions

### 2.1 Match Winner (1X2)

```python
MARKET = "match_winner"
CODE = "match_winner"
SELECTIONS = ["home_win", "draw", "away_win"]

PREDICTION_REQUIREMENTS = {
    "min_data_quality": "c",
    "min_sample_size": 50,
    "primary_models": ["poisson", "dixon_coles", "elo", "xgboost", "lightgbm"],
    "calibration_required": True,
    "min_confidence": "low"
}

FEATURES = [
    "home_elo", "away_elo", "elo_difference",
    "home_form", "away_form",
    "home_xg_avg", "away_xg_avg",
    "home_xga_avg", "away_xga_avg",
    "head_to_head",
    "home_advantage",
    "rest_days_diff",
    "league_strength"
]
```

### 2.2 Both Teams To Score (BTTS)

```python
MARKET = "btts"
CODE = "btts_yes"
SELECTIONS = ["yes", "no"]

PREDICTION_REQUIREMENTS = {
    "min_data_quality": "b",
    "min_sample_size": 100,
    "primary_models": ["poisson", "xgboost", "lightgbm"],
    "calibration_required": True,
    "min_confidence": "medium"
}

FEATURES = [
    "home_btts_rate", "away_btts_rate",
    "home_xg", "away_xg",
    "home_clean_sheet_rate", "away_clean_sheet_rate",
    "home_failed_to_score_rate", "away_failed_to_score_rate",
    "over_25_rate_home", "over_25_rate_away",
    "attack_vs_defense_strength"
]
```

### 2.3 Goals Over/Under

```python
MARKET = "goals"
CODE = "over_2_5"
SELECTIONS = ["over_0_5", "over_1_5", "over_2_5", "over_3_5", "under_2_5", "under_3_5"]

PREDICTION_REQUIREMENTS = {
    "min_data_quality": "b",
    "min_sample_size": 80,
    "primary_models": ["poisson", "dixon_coles", "xgboost"],
    "calibration_required": True,
    "min_confidence": "medium"
}

FEATURES = [
    "home_expected_goals", "away_expected_goals",
    "combined_expected_goals",
    "home_over_25_rate", "away_over_25_rate",
    "home_btts_rate", "away_btts_rate",
    "attack_strength", "defense_strength"
]
```

### 2.4 Corners

```python
MARKET = "corners"
CODE = "corners_over_8_5"
SELECTIONS = ["over_6_5", "over_7_5", "over_8_5", "over_9_5", "over_10_5", "under_8_5"]

PREDICTION_REQUIREMENTS = {
    "min_data_quality": "b",
    "min_sample_size": 100,
    "primary_models": ["xgboost", "lightgbm"],
    "calibration_required": True,
    "min_confidence": "medium"
}

FEATURES = [
    "home_corners_avg", "away_corners_avg",
    "home_corners_home_avg", "away_corners_away_avg",
    "home_shots_avg", "away_shots_avg",
    "home_attack_strength", "away_attack_strength",
    "league_avg_corners",
    "referee_avg_corners"
]

# League-specific adjustments
LEAGUE_ADJUSTMENTS = {
    "Premier League": {"base_line": 10.0, "variance": 2.5},
    "La Liga": {"base_line": 8.5, "variance": 2.0},
    "Bundesliga": {"base_line": 9.5, "variance": 2.5},
    "Serie A": {"base_line": 9.0, "variance": 2.0}
}
```

### 2.5 Cards

```python
MARKET = "cards"
CODE = "cards_over_3_5"
SELECTIONS = ["over_2_5", "over_3_5", "over_4_5", "over_5_5", "under_3_5"]

PREDICTION_REQUIREMENTS = {
    "min_data_quality": "b",
    "min_sample_size": 100,
    "primary_models": ["xgboost", "lightgbm"],
    "calibration_required": True,
    "min_confidence": "medium"
}

FEATURES = [
    "home_cards_avg", "away_cards_avg",
    "home_fouls_avg", "away_fouls_avg",
    "referee_avg_cards",
    "league_avg_cards",
    "derby_factor",
    "stakes_factor",
    "home_discipline", "away_discipline"
]

# Referee-specific adjustments
REFEREE_WEIGHTS = {
    "strict": 1.2,
    "moderate": 1.0,
    "lenient": 0.8
}
```

---

## 3. Market Reliability Scoring

### 3.1 Reliability Calculation

```python
def calculate_market_reliability(
    market_code: str,
    league: str = None
) -> dict:
    """
    Calculate reliability score for a market.
    Score based on historical backtest performance.
    """
    # Fetch historical performance
    performance = get_market_performance(market_code, league)

    # Components
    accuracy_score = performance["accuracy"] * 100
    calibration_score = (1 - performance["calibration_error"]) * 100
    sample_score = min(100, performance["sample_size"] / 10)
    consistency_score = (1 - performance["std_dev"]) * 100

    # Weighted reliability
    reliability = (
        accuracy_score * 0.35 +
        calibration_score * 0.30 +
        sample_score * 0.20 +
        consistency_score * 0.15
    )

    return {
        "reliability_score": round(reliability, 1),
        "accuracy_score": round(accuracy_score, 1),
        "calibration_score": round(calibration_score, 1),
        "sample_score": round(sample_score, 1),
        "consistency_score": round(consistency_score, 1),
        "recommendation": get_reliability_recommendation(reliability)
    }


def get_reliability_recommendation(score: float) -> str:
    if score >= 85:
        return "HIGHLY RELIABLE - Use in top picks"
    elif score >= 75:
        return "RELIABLE - Suitable for accumulation"
    elif score >= 65:
        return "MODERATE - Use with caution"
    elif score >= 50:
        return "LOW - Secondary consideration"
    else:
        return "UNRELIABLE - Avoid for key selections"
```

### 3.2 Default Reliability Scores

| Market | Default Score | Notes |
|--------|--------------|-------|
| Match Winner | 92 | Most historical data |
| Draw No Bet | 88 | Derived from 1X2 |
| Over/Under 2.5 | 91 | Strong xG correlation |
| BTTS | 89 | Good historical fit |
| Corners Over 8.5 | 81 | Data quality varies |
| Cards Over 3.5 | 77 | Referee-dependent |
| Shots on Target | 71 | Tracking inconsistent |
| Fouls | 67 | High variance |
| Throw-ins | 48 | Poor data quality |

---

## 4. League-Specific Market Intelligence

### 4.1 League Performance Matrix

```python
LEAGUE_MARKET_PERFORMANCE = {
    "Premier League": {
        "match_winner": {"accuracy": 0.58, "calibration": 0.95, "sample": 3800},
        "btts": {"accuracy": 0.53, "calibration": 0.92, "sample": 3800},
        "over_2_5": {"accuracy": 0.55, "calibration": 0.93, "sample": 3800},
        "corners_over_8_5": {"accuracy": 0.54, "calibration": 0.88, "sample": 3500},
        "cards_over_3_5": {"accuracy": 0.51, "calibration": 0.85, "sample": 3500}
    },
    "La Liga": {
        "match_winner": {"accuracy": 0.56, "calibration": 0.93, "sample": 3800},
        "btts": {"accuracy": 0.52, "calibration": 0.90, "sample": 3800},
        "over_2_5": {"accuracy": 0.56, "calibration": 0.91, "sample": 3800},
        "corners_over_8_5": {"accuracy": 0.51, "calibration": 0.85, "sample": 3000},
        "cards_over_3_5": {"accuracy": 0.50, "calibration": 0.82, "sample": 3000}
    },
    "Bundesliga": {
        "match_winner": {"accuracy": 0.57, "calibration": 0.94, "sample": 3060},
        "btts": {"accuracy": 0.55, "calibration": 0.91, "sample": 3060},
        "over_2_5": {"accuracy": 0.58, "calibration": 0.94, "sample": 3060},
        "corners_over_8_5": {"accuracy": 0.56, "calibration": 0.87, "sample": 2800},
        "cards_over_3_5": {"accuracy": 0.52, "calibration": 0.84, "sample": 2800}
    },
    "Serie A": {
        "match_winner": {"accuracy": 0.55, "calibration": 0.92, "sample": 3800},
        "btts": {"accuracy": 0.51, "calibration": 0.89, "sample": 3800},
        "over_2_5": {"accuracy": 0.54, "calibration": 0.90, "sample": 3800},
        "corners_over_8_5": {"accuracy": 0.50, "calibration": 0.84, "sample": 3200},
        "cards_over_3_5": {"accuracy": 0.49, "calibration": 0.81, "sample": 3200}
    },
    "Ligue 1": {
        "match_winner": {"accuracy": 0.54, "calibration": 0.91, "sample": 3800},
        "btts": {"accuracy": 0.50, "calibration": 0.88, "sample": 3800},
        "over_2_5": {"accuracy": 0.53, "calibration": 0.89, "sample": 3800},
        "corners_over_8_5": {"accuracy": 0.49, "calibration": 0.83, "sample": 3000},
        "cards_over_3_5": {"accuracy": 0.48, "calibration": 0.80, "sample": 3000}
    }
}
```

---

## 5. Market Selection Rules

### 5.1 Auto-Generation Rules

```python
MARKET_SELECTION_RULES = {
    "tier_1_leagues": {
        "auto_generate": True,
        "markets": ["match_winner", "draw_no_bet", "btts", "over_2_5", "over_3_5",
                   "corners_over_8_5", "corners_over_9_5", "cards_over_3_5", "cards_over_4_5"]
    },
    "tier_2_leagues": {
        "auto_generate": True,
        "markets": ["match_winner", "btts", "over_2_5", "corners_over_8_5", "cards_over_3_5"]
    },
    "tier_3_leagues": {
        "auto_generate": False,
        "markets": ["match_winner", "over_2_5"],
        "min_data_quality": "b"
    },
    "tier_4_leagues": {
        "auto_generate": False,
        "markets": ["match_winner"],
        "min_data_quality": "a"
    }
}
```

### 5.2 Value Threshold by Market

```python
MARKET_VALUE_THRESHOLDS = {
    "match_winner": {"min_edge": 5.0, "min_prob": 0.55},
    "draw_no_bet": {"min_edge": 6.0, "min_prob": 0.55},
    "btts": {"min_edge": 7.0, "min_prob": 0.55},
    "over_2_5": {"min_edge": 5.0, "min_prob": 0.55},
    "over_3_5": {"min_edge": 8.0, "min_prob": 0.60},
    "corners_over_8_5": {"min_edge": 8.0, "min_prob": 0.58},
    "corners_over_9_5": {"min_edge": 10.0, "min_prob": 0.60},
    "cards_over_3_5": {"min_edge": 8.0, "min_prob": 0.58},
    "cards_over_4_5": {"min_edge": 10.0, "min_prob": 0.60}
}
```

---

## 6. Document History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-08-29 | System | Initial specification |

---

## 7. Related Documents

- [04-PREDICTION-ENGINE-SPEC.md](04-PREDICTION-ENGINE-SPEC.md)
- [06-LONGBET-OPTIMIZER.md](06-LONGBET-OPTIMIZER.md)
- [08-BACKTESTING-SPEC.md](08-BACKTESTING-SPEC.md)
