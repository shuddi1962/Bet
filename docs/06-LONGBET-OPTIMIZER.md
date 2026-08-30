# 06 - LongBet Optimizer Specification

## Document Info
- **Version**: 1.0
- **Date**: 2026-08-29
- **Status**: APPROVED

---

## 1. Optimizer Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         LONG BET OPTIMIZER                                   │
│                                                                              │
│  INPUT                           PROCESSING                      OUTPUT       │
│  ─────                           ───────────                      ──────     │
│                                                                              │
│  Candidates ───────────────────▶ Filter Engine ──────────────▶ Qualified      │
│  (Selections with prob/odds)    │                                 │         │
│                                 ▼                                 ▼         │
│                          Correlation Engine                               │
│                                 │                                        │
│                                 ▼                                        │
│                          Monte Carlo Simulator                             │
│                                 │                                        │
│                                 ▼                                         │
│                    ┌─────────────────────────┐                           │
│                    │   OPTIMIZATION ENGINE    │                           │
│                    │                          │                           │
│                    │  ┌────────────────────┐  │                           │
│                    │  │    SAFE SLIP      │  │                           │
│                    │  │  (Highest prob)   │  │                           │
│                    │  └────────────────────┘  │                           │
│                    │                          │                           │
│                    │  ┌────────────────────┐  │                           │
│                    │  │  BALANCED SLIP    │  │                           │
│                    │  │  (Prob + Value)   │  │                           │
│                    │  └────────────────────┘  │                           │
│                    │                          │                           │
│                    │  ┌────────────────────┐  │                           │
│                    │  │   VALUE SLIP      │  │                           │
│                    │  │  (EV focused)     │  │                           │
│                    │  └────────────────────┘  │                           │
│                    │                          │                           │
│                    │  ┌────────────────────┐  │                           │
│                    │  │  MARKET SLIPS    │  │                           │
│                    │  │  (Goals/Corners)  │  │                           │
│                    │  └────────────────────┘  │                           │
│                    │                          │                           │
│                    │  ┌────────────────────┐  │                           │
│                    │  │   LONG BET       │  │                           │
│                    │  │  (Optimizer)     │  │                           │
│                    │  └────────────────────┘  │                           │
│                    └──────────────────────────┘                           │
│                                          │                                │
│                                          ▼                                 │
│                               ┌─────────────────┐                          │
│                               │  SLIP OUTPUT   │                          │
│                               └─────────────────┘                          │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Core Concepts

### 2.1 Independent Probability Assumption Violation

**Critical**: Accumulator probability is NOT simply:
```
P(all) = P1 × P2 × P3 × ... × Pn  ❌ WRONG
```

This assumes independence which is violated by:
- Same league correlation
- Same match markets
- Team-based dependencies
- Market correlations (BTTS ↔ Over 2.5)

### 2.2 Correlation Correction

```python
def calculate_combined_probability(
    selections: List[Selection],
    correlations: Dict[Tuple, float]
) -> float:
    """
    Calculate probability accounting for correlation.
    """
    if len(selections) == 1:
        return selections[0].probability

    # Independent probability
    independent_prob = np.prod([s.probability for s in selections])

    # Calculate average correlation
    avg_corr = calculate_average_correlation(selections, correlations)

    # Correlation adjustment (simplified)
    # Higher correlation → lower combined probability
    adjustment = 1 + (avg_corr * 0.5)

    # Adjusted probability
    adjusted_prob = independent_prob / adjustment

    return max(0.001, min(0.999, adjusted_prob))
```

---

## 3. Correlation Engine

### 3.1 Correlation Types

| Type | Example | Correlation |
|------|---------|-------------|
| Same Match | 1X2 + BTTS | 0.85 |
| Same League | Two Premier League picks | 0.15 |
| Cross-League | PL + La Liga picks | 0.05 |
| Market | BTTS + Over 2.5 | 0.45 |
| Team | Same team in multiple legs | 0.70 |
| Time | Same day picks | 0.10 |

### 3.2 Correlation Matrix

```python
MARKET_CORRELATIONS = {
    ("match_winner", "draw_no_bet"): 0.90,
    ("match_winner", "over_2_5"): 0.35,
    ("match_winner", "btts"): 0.30,
    ("match_winner", "corners_over_8_5"): 0.20,
    ("match_winner", "cards_over_3_5"): 0.15,
    ("btts", "over_2_5"): 0.55,
    ("btts", "corners_over_8_5"): 0.35,
    ("over_2_5", "corners_over_8_5"): 0.30,
    ("corners_over_8_5", "cards_over_3_5"): 0.25,
    ("cards_over_3_5", "fouls_over_25"): 0.60,
}

LEAGUE_CORRELATIONS = {
    "same_league": 0.15,
    "same_country": 0.10,
    "cross_league": 0.05,
}

TIME_CORRELATIONS = {
    "same_day": 0.08,
    "same_weekend": 0.05,
    "different_week": 0.02,
}
```

### 3.3 Correlation Calculation

```python
def calculate_total_correlation(
    selections: List[Selection],
    correlation_config: dict
) -> dict:
    """
    Calculate comprehensive correlation score.
    """
    correlations = {
        "market": [],
        "league": [],
        "team": [],
        "time": []
    }

    for i, sel1 in enumerate(selections):
        for sel2 in selections[i+1:]:
            # Market correlation
            market_key = tuple(sorted([sel1.market, sel2.market]))
            if market_key in MARKET_CORRELATIONS:
                correlations["market"].append(MARKET_CORRELATIONS[market_key])

            # Same match
            if sel1.fixture_id == sel2.fixture_id:
                correlations["market"].append(0.85)

            # League correlation
            if sel1.league == sel2.league:
                correlations["league"].append(LEAGUE_CORRELATIONS["same_league"])

            # Team correlation
            if sel1.team in [sel2.home_team, sel2.away_team]:
                correlations["team"].append(0.70)

            # Time correlation
            if sel1.date == sel2.date:
                correlations["time"].append(TIME_CORRELATIONS["same_day"])

    # Weighted average
    weights = {"market": 0.4, "league": 0.2, "team": 0.3, "time": 0.1}

    avg_correlations = {}
    for cat, vals in correlations.items():
        avg_correlations[cat] = np.mean(vals) if vals else 0

    total_correlation = sum(
        avg_correlations[cat] * weights[cat]
        for cat in weights
    )

    return {
        "total_correlation": round(total_correlation, 3),
        "by_category": {k: round(v, 3) for k, v in avg_correlations.items()},
        "correlation_level": get_correlation_level(total_correlation)
    }
```

---

## 4. Slip Generation

### 4.1 SAFE Slip

**Goal**: Highest probability selections

```python
def generate_safe_slip(
    candidates: List[Selection],
    size: int = 3,
    max_correlation: float = 0.3
) -> Slip:
    """
    Generate safest slip (highest probabilities).
    """
    filtered = filter_candidates(candidates, {
        "min_probability": 0.65,
        "min_data_quality": "c",
        "max_correlation": max_correlation
    })

    # Sort by probability descending
    sorted_candidates = sorted(filtered, key=lambda x: x.probability, reverse=True)

    # Select top N with correlation check
    selected = []
    for candidate in sorted_candidates:
        if len(selected) >= size:
            break

        # Check correlation with existing selections
        temp_selected = selected + [candidate]
        if check_correlation_constraint(temp_selected, max_correlation):
            selected.append(candidate)

    return build_slip("SAFE", selected)
```

### 4.2 BALANCED Slip

**Goal**: Balance probability and value

```python
def generate_balanced_slip(
    candidates: List[Selection],
    size: int = 4,
    max_correlation: float = 0.35
) -> Slip:
    """
    Generate balanced slip (probability + value).
    """
    filtered = filter_candidates(candidates, {
        "min_probability": 0.60,
        "min_data_quality": "c",
        "max_correlation": max_correlation
    })

    # Score each candidate
    scored = []
    for candidate in filtered:
        ev = calculate_ev(candidate.probability, candidate.odds)
        prob_score = candidate.probability * 100
        ev_score = min(ev * 100, 30)  # Cap EV contribution

        # Weighted score
        score = (prob_score * 0.6) + (ev_score * 0.4)
        scored.append((score, candidate))

    scored.sort(reverse=True)

    # Select top N with correlation check
    selected = []
    for score, candidate in scored:
        if len(selected) >= size:
            break
        if check_correlation_constraint(selected + [candidate], max_correlation):
            selected.append(candidate)

    return build_slip("BALANCED", selected)
```

### 4.3 VALUE Slip

**Goal**: Maximum expected value

```python
def generate_value_slip(
    candidates: List[Selection],
    size: int = 4,
    min_ev: float = 0.05,
    max_correlation: float = 0.40
) -> Slip:
    """
    Generate value-focused slip.
    """
    filtered = filter_candidates(candidates, {
        "min_probability": 0.55,
        "min_ev": min_ev,
        "min_data_quality": "b",
        "max_correlation": max_correlation
    })

    # Sort by EV descending
    scored = [(calculate_ev(c.probability, c.odds), c) for c in filtered]
    scored.sort(reverse=True)

    # Select top N with correlation check
    selected = []
    for ev, candidate in scored:
        if len(selected) >= size:
            break
        if check_correlation_constraint(selected + [candidate], max_correlation):
            selected.append(candidate)

    return build_slip("VALUE", selected)
```

### 4.4 LONG BET Slip

**Goal**: Optimized combination via genetic algorithm

```python
def generate_longbet_slip(
    candidates: List[Selection],
    target_odds_range: tuple = (5.0, 50.0),
    max_correlation: float = 0.35,
    max_size: int = 8
) -> Slip:
    """
    Generate optimized long bet slip using genetic algorithm.
    """
    # Initialize population
    population_size = 100
    generations = 50

    def fitness(slip_candidates):
        if not slip_candidates:
            return 0

        combined_odds = np.prod([c.odds for c in slip_candidates])

        # Check constraints
        if combined_odds < target_odds_range[0]:
            return 0
        if combined_odds > target_odds_range[1]:
            return 0
        if len(slip_candidates) > max_size:
            return 0

        # Correlation penalty
        corr = calculate_total_correlation(slip_candidates)
        if corr["total_correlation"] > max_correlation:
            return 0

        # Fitness = combined probability * odds factor
        prob = calculate_combined_probability(slip_candidates)
        return prob * np.sqrt(combined_odds)

    # Run genetic algorithm
    best_slip = genetic_algorithm(
        candidates=candidates,
        fitness=fitness,
        population_size=population_size,
        generations=generations,
        mutation_rate=0.1,
        crossover_rate=0.7
    )

    return build_slip("LONGBET", best_slip)
```

---

## 5. Monte Carlo Simulation

### 5.1 Simulation Engine

```python
def monte_carlo_simulation(
    selections: List[Selection],
    n_simulations: int = 100000,
    correlation_matrix: dict = None
) -> dict:
    """
    Run Monte Carlo simulation for slip outcomes.
    """
    n = len(selections)
    probs = np.array([s.probability for s in selections])
    odds = np.array([s.odds for s in selections])

    # Generate independent outcomes
    independent_outcomes = np.random.binomial(1, probs, (n_simulations, n))

    # Apply correlation adjustment
    if correlation_matrix:
        correlated_outcomes = apply_correlation(
            independent_outcomes,
            correlation_matrix,
            correlation_strength=0.3
        )
    else:
        correlated_outcomes = independent_outcomes

    # Calculate results
    all_won = correlated_outcomes.all(axis=1)
    any_won = correlated_outcomes.any(axis=1)
    none_won = ~any_won

    # Payouts
    combined_odds = np.prod(odds)
    payouts = np.zeros(n_simulations)
    payouts[all_won] = combined_odds

    return {
        "win_rate": round(all_won.mean(), 4),
        "partial_win_rate": round(any_won.mean() - all_won.mean(), 4),
        "loss_rate": round(none_won.mean(), 4),
        "avg_payout": round(payouts.mean(), 2),
        "median_payout": round(np.median(payouts), 2),
        "p5_payout": round(np.percentile(payouts, 5), 2),
        "p25_payout": round(np.percentile(payouts, 25), 2),
        "p75_payout": round(np.percentile(payouts, 75), 2),
        "p95_payout": round(np.percentile(payouts, 95), 2),
        "expected_value": round(payouts.mean() - 1, 4),
        "roi_percent": round((payouts.mean() - 1) * 100, 2),
        "n_simulations": n_simulations
    }
```

---

## 6. Slip Output Format

### 6.1 Complete Slip Object

```python
{
    "slip_id": "uuid",
    "name": "SAFE",
    "type": "safe|balanced|value|market|longbet",

    "selections": [
        {
            "fixture": {
                "id": 12345,
                "home_team": "Arsenal",
                "away_team": "Chelsea",
                "kickoff": "2026-08-29T16:30:00Z",
                "competition": "Premier League"
            },
            "market": "match_winner",
            "selection": "home_win",
            "probability": 0.68,
            "fair_odds": 1.47,
            "available_odds": 1.70,
            "confidence": "high",
            "data_quality": "a",
            "edge": 8.5,
            "ev": 0.156
        },
        # ... more selections
    ],

    "combined": {
        "odds": 6.89,
        "probability": 0.145,
        "adjusted_probability": 0.132,
        "expected_value": 0.078
    },

    "correlation": {
        "total": 0.22,
        "market": 0.18,
        "league": 0.15,
        "team": 0.0,
        "time": 0.08,
        "level": "moderate"
    },

    "simulation": {
        "n_simulations": 100000,
        "win_rate": 0.134,
        "expected_value": 0.078,
        "p5_payout": 0,
        "p95_payout": 6.89,
        "roi_percent": 7.8
    },

    "risk": {
        "level": "medium",
        "factors": ["3 legs", "moderate correlation", "Premier League"],
        "warnings": []
    },

    "audit": {
        "generated_at": "2026-08-29T10:00:00Z",
        "model_version": "ensemble_v1.4.2",
        "correlation_version": "v2"
    }
}
```

---

## 7. Configuration

### 7.1 Default Parameters

```python
DEFAULT_CONFIG = {
    "safe_slip": {
        "size": 3,
        "min_probability": 0.65,
        "max_correlation": 0.30,
        "min_data_quality": "c"
    },
    "balanced_slip": {
        "size": 4,
        "min_probability": 0.60,
        "max_correlation": 0.35,
        "min_data_quality": "c"
    },
    "value_slip": {
        "size": 4,
        "min_probability": 0.55,
        "min_edge": 5.0,
        "max_correlation": 0.40,
        "min_data_quality": "b"
    },
    "longbet_slip": {
        "min_size": 4,
        "max_size": 10,
        "target_odds_min": 5.0,
        "target_odds_max": 50.0,
        "max_correlation": 0.35
    },
    "monte_carlo": {
        "n_simulations": 100000,
        "correlation_strength": 0.3
    }
}
```

---

## 8. Document History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-08-29 | System | Initial specification |

---

## 9. Related Documents

- [01-MASTER-ARCHITECTURE.md](01-MASTER-ARCHITECTURE.md)
- [05-MARKET-SPECIFICATION.md](05-Market-Specification.md)
- [08-BACKTESTING-SPEC.md](08-Backtesting-Spec.md)
