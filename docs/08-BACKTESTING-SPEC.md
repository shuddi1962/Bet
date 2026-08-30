# 08 - Backtesting Specification

## Document Info
- **Version**: 1.0
- **Date**: 2026-08-29
- **Status**: APPROVED

---

## 1. Backtesting Principles

### 1.1 Critical Rules

1. **No look-ahead leakage** - Features only use data available before match
2. **Walk-forward validation** - Mimic real deployment conditions
3. **Reproducibility** - Same input always produces same output
4. **Comprehensive metrics** - Beyond accuracy
5. **Stratified analysis** - By market, league, odds range, etc.

### 1.2 Leakage Detection

```python
class LeakageDetector:
    """
    Detect potential look-ahead leakage in backtests.
    """

    LEAKAGE_PATTERNS = {
        "future_data_used": [
            "post_match_stats",
            "future_odds",
            "future_lineups"
        ],
        "data_snooping": [
            "selective_feature_engineering",
            "hyperparameter_tuning_on_test"
        ]
    }

    def check_for_leakage(
        self,
        predictions: List[Prediction],
        features: Dict
    ) -> dict:
        """
        Check for common leakage patterns.
        """
        warnings = []

        # Check feature timestamps
        for feature_name, feature_data in features.items():
            if self._contains_future_data(feature_data):
                warnings.append({
                    "type": "future_data",
                    "feature": feature_name,
                    "severity": "critical"
                })

        # Check prediction distribution
        if self._suspicious_accuracy(predictions):
            warnings.append({
                "type": "accuracy_anomaly",
                "message": "Accuracy suspiciously high - check for leakage",
                "severity": "high"
            })

        # Check temporal patterns
        if self._improving_over_time(predictions):
            warnings.append({
                "type": "temporal_leakage",
                "message": "Later predictions significantly better",
                "severity": "medium"
            })

        return {
            "leakage_detected": len(warnings) > 0,
            "warnings": warnings
        }
```

---

## 2. Walk-Forward Validation

### 2.1 Walk-Forward Design

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        WALK-FORWARD VALIDATION                             │
│                                                                              │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐       │
│  │ TRAIN    │ │ TRAIN    │ │ TRAIN    │ │ TRAIN    │ │ TRAIN    │       │
│  │ 2018-20  │ │ 2019-21  │ │ 2020-22  │ │ 2021-23  │ │ 2022-24  │       │
│  └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘       │
│       │            │            │            │            │               │
│       ▼            ▼            ▼            ▼            ▼               │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐     │
│  │ VALIDATE │ │ VALIDATE │ │ VALIDATE │ │ VALIDATE │ │ VALIDATE │     │
│  │ 2021     │ │ 2022     │ │ 2023     │ │ 2024     │ │ 2025     │     │
│  └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘     │
│       │            │            │            │            │               │
│       ▼            ▼            ▼            ▼            ▼               │
│  ┌──────────────────────────────────────────────────────────────┐       │
│  │                    AGGREGATE RESULTS                            │       │
│  └──────────────────────────────────────────────────────────────┘       │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 2.2 Walk-Forward Implementation

```python
class WalkForwardBacktester:
    def __init__(
        self,
        model,
        train_window_years: int = 2,
        test_window_years: int = 1,
        step_years: int = 1
    ):
        self.model = model
        self.train_window = train_window_years * 365
        self.test_window = test_window_years * 365
        self.step = step_years * 365

    def run(
        self,
        matches: List[Match],
        min_train_size: int = 200
    ) -> BacktestResults:
        """
        Run walk-forward backtest.
        """
        sorted_matches = sorted(matches, key=lambda x: x.date)
        results = []

        current_date = sorted_matches[0].date + timedelta(days=self.train_window)

        while current_date < sorted_matches[-1].date:
            # Split data
            train_end = current_date
            test_start = current_date + timedelta(days=1)
            test_end = min(
                test_start + timedelta(days=self.test_window),
                sorted_matches[-1].date
            )

            train_data = [
                m for m in sorted_matches
                if train_end - timedelta(days=self.train_window) <= m.date <= train_end
            ]

            test_data = [
                m for m in sorted_matches
                if test_start <= m.date <= test_end
            ]

            if len(train_data) < min_train_size:
                current_date += timedelta(days=self.step)
                continue

            # Train
            self.model.fit(train_data)

            # Test
            period_results = self._evaluate(test_data)
            results.append({
                "period_start": test_start,
                "period_end": test_end,
                "sample_size": len(test_data),
                **period_results
            })

            current_date += timedelta(days=self.step)

        return self._aggregate_results(results)
```

---

## 3. Metrics

### 3.1 Core Metrics

```python
class BacktestMetrics:
    @staticmethod
    def accuracy(predictions: List[Prediction], outcomes: List[int]) -> float:
        """Hit rate - percentage correct."""
        if not predictions:
            return 0.0
        correct = sum(1 for p, o in zip(predictions, outcomes) if p == o)
        return correct / len(predictions)

    @staticmethod
    def brier_score(probabilities: List[float], outcomes: List[int]) -> float:
        """
        Brier Score - measures accuracy of probabilistic forecasts.
        Lower is better (0 = perfect).
        """
        if not probabilities:
            return 0.0
        return np.mean([
            (p - o) ** 2
            for p, o in zip(probabilities, outcomes)
        ])

    @staticmethod
    def log_loss(
        probabilities: List[float],
        outcomes: List[int],
        eps: float = 1e-15
    ) -> float:
        """
        Log Loss - penalizes confident wrong predictions.
        Lower is better (0 = perfect).
        """
        if not probabilities:
            return 0.0
        probs = np.clip(probabilities, eps, 1 - eps)
        return -np.mean([
            o * np.log(p) + (1 - o) * np.log(1 - p)
            for p, o in zip(probs, outcomes)
        ])

    @staticmethod
    def expected_calibration_error(
        probabilities: List[float],
        outcomes: List[int],
        n_bins: int = 10
    ) -> float:
        """
        ECE - measures calibration quality.
        Lower is better (0 = perfectly calibrated).
        """
        bins = np.linspace(0, 1, n_bins + 1)
        ece = 0.0

        for i in range(n_bins):
            mask = (probabilities > bins[i]) & (probabilities <= bins[i + 1])
            if mask.sum() > 0:
                bin_accuracy = outcomes[mask].mean()
                bin_confidence = probabilities[mask].mean()
                ece += mask.sum() * abs(bin_accuracy - bin_confidence)

        return ece / len(probabilities)
```

### 3.2 ROI Metrics

```python
class ROIMetrics:
    @staticmethod
    def calculate_roi(
        predictions: List[Prediction],
        outcomes: List[int],
        odds: List[float],
        stake: float = 1.0
    ) -> dict:
        """
        Calculate ROI and related metrics.
        """
        n = len(predictions)
        if n == 0:
            return {"roi": 0, "yield": 0, "profit": 0}

        wins = sum(1 for i, o in enumerate(outcomes) if o == 1 and predictions[i] == 1)
        total_staked = n * stake
        gross_return = sum(
            odds[i] * stake
            for i, o in enumerate(outcomes)
            if o == 1 and predictions[i] == 1
        )

        profit = gross_return - total_staked
        roi = (profit / total_staked) * 100
        yield_rate = (gross_return / total_staked - 1) * 100

        return {
            "roi": round(roi, 2),
            "yield": round(yield_rate, 2),
            "profit": round(profit, 2),
            "total_staked": round(total_staked, 2),
            "gross_return": round(gross_return, 2),
            "hit_rate": round(wins / n, 4) if n > 0 else 0,
            "n_bets": n
        }

    @staticmethod
    def calculate_clv(
        predictions: List[Prediction],
        closing_odds: List[float],
        outcomes: List[int]
    ) -> dict:
        """
        Closing Line Value - measures prediction vs closing line.
        """
        if not predictions:
            return {"clv": 0, "clv_percent": 0}

        value = [
            (1 / p - 1 / closing_odds[i]) * outcomes[i]
            for i, p in enumerate(predictions)
            if closing_odds[i] > 0
        ]

        return {
            "clv": round(np.mean(value), 4),
            "clv_percent": round(np.mean(value) * 100, 2)
        }
```

### 3.3 Bucket Analysis

```python
def probability_bucket_analysis(
    predictions: List[float],
    outcomes: List[int],
    n_buckets: int = 10
) -> dict:
    """
    Analyze performance by probability bucket.
    Shows if model is well-calibrated.
    """
    buckets = []
    bucket_size = 100 / n_buckets

    for i in range(n_buckets):
        lower = i * bucket_size / 100
        upper = (i + 1) * bucket_size / 100

        mask = (predictions >= lower) & (predictions < upper)
        bucket_preds = [predictions[j] for j in range(len(predictions)) if mask[j]]
        bucket_outcomes = [outcomes[j] for j in range(len(outcomes)) if mask[j]]

        if bucket_outcomes:
            buckets.append({
                "range": f"{int(lower*100)}-{int(upper*100)}%",
                "count": len(bucket_outcomes),
                "avg_predicted": round(np.mean(bucket_preds) * 100, 1),
                "actual_rate": round(np.mean(bucket_outcomes) * 100, 1),
                "difference": round(
                    (np.mean(bucket_outcomes) - np.mean(bucket_preds)) * 100, 1
                )
            })
        else:
            buckets.append({
                "range": f"{int(lower*100)}-{int(upper*100)}%",
                "count": 0,
                "avg_predicted": 0,
                "actual_rate": 0,
                "difference": 0
            })

    return {"buckets": buckets}
```

---

## 4. Backtest Output

### 4.1 Complete Results Object

```python
{
    "backtest_id": "uuid",
    "model": "ensemble_v1.4.2",
    "period": {
        "start": "2018-01-01",
        "end": "2026-08-28"
    },
    "configuration": {
        "train_window_years": 2,
        "test_window_years": 1,
        "min_sample_size": 200
    },

    "overall_metrics": {
        "total_predictions": 5000,
        "accuracy": 0.573,
        "brier_score": 0.215,
        "log_loss": 0.625,
        "expected_calibration_error": 0.038,
        "auc_roc": 0.72
    },

    "roi_metrics": {
        "roi": 8.5,
        "yield": 8.5,
        "profit": 425.0,
        "hit_rate": 0.573,
        "avg_odds": 1.85
    },

    "closing_line_value": {
        "clv": 0.023,
        "clv_percent": 2.3
    },

    "by_market": {
        "match_winner": {
            "n": 5000,
            "accuracy": 0.58,
            "brier": 0.21,
            "roi": 9.2
        },
        "btts": {
            "n": 4500,
            "accuracy": 0.53,
            "brier": 0.24,
            "roi": 5.1
        }
    },

    "by_league": {
        "Premier League": {
            "n": 1200,
            "accuracy": 0.59,
            "brier": 0.20,
            "roi": 11.2
        }
    },

    "by_odds_range": {
        "1.30-1.50": {"n": 500, "accuracy": 0.72, "roi": 6.1},
        "1.50-2.00": {"n": 1500, "accuracy": 0.58, "roi": 9.8},
        "2.00-3.00": {"n": 2000, "accuracy": 0.45, "roi": 5.2},
        "3.00+": {"n": 1000, "accuracy": 0.32, "roi": -3.5}
    },

    "by_confidence": {
        "high": {"n": 1500, "accuracy": 0.68, "roi": 15.2},
        "medium": {"n": 2500, "accuracy": 0.55, "roi": 6.8},
        "low": {"n": 1000, "accuracy": 0.48, "roi": 1.2}
    },

    "probability_buckets": [
        {"range": "50-55%", "count": 500, "actual_rate": 0.52},
        {"range": "55-60%", "count": 800, "actual_rate": 0.57},
        {"range": "60-65%", "count": 1000, "actual_rate": 0.62},
        {"range": "65-70%", "count": 900, "actual_rate": 0.67},
        {"range": "70-75%", "count": 600, "actual_rate": 0.71}
    ],

    "leakage_check": {
        "detected": False,
        "warnings": []
    },

    "stability": {
        "rolling_accuracy_std": 0.04,
        "monthly_roi_std": 3.2,
        "drawdown": {
            "max_drawdown": 8.5,
            "max_drawdown_period": "2023-03"
        }
    }
}
```

---

## 5. Document History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-08-29 | System | Initial specification |

---

## 6. Related Documents

- [04-PREDICTION-ENGINE-SPEC.md](04-PREDICTION-ENGINE-SPEC.md)
- [05-MARKET-SPECIFICATION.md](05-Market-Specification.md)
- [11-MODEL-GOVERNANCE.md](11-MODEL-GOVERNANCE.md)
