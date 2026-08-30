# 11 - Model Governance Specification

## Document Info
- **Version**: 1.0
- **Date**: 2026-08-29
- **Status**: APPROVED

---

## 1. Model Lifecycle

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           MODEL LIFECYCLE                                   │
│                                                                              │
│  ┌──────────┐    ┌──────────┐    ┌──────────┐    ┌──────────┐    ┌────────┐ │
│  │EXPERIMENTAL│───▶│ CANDIDATE│───▶│PRODUCTION│───▶│ MONITORED│───▶│RETIRED│ │
│  └──────────┘    └──────────┘    └──────────┘    └──────────┘    └────────┘ │
│       │              │               │               │                  │    │
│       │              │               │               │                  │    │
│       ▼              ▼               ▼               ▼                  │    │
│  Development     Backtesting     Champion        Performance             │    │
│  & Research      & Validation    Model          Tracking                 │    │
│                                                                              │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                     CHAMPION / CHALLENGER                           │   │
│  │                                                                      │   │
│  │    ┌─────────────┐         ┌─────────────┐                         │   │
│  │    │  CHAMPION   │◀───────▶│ CHALLENGER  │                         │   │
│  │    │  v1.3.2     │  if     │  v1.4.0     │                         │   │
│  │    │  (current)  │ beats   │  (new)      │                         │   │
│  │    └─────────────┘         └─────────────┘                         │   │
│  │                                                                      │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Model Registry

### 2.1 Registry Schema

```python
class ModelRegistry:
    def register(
        self,
        name: str,
        version: str,
        model_type: str,
        model_path: str,
        config: dict,
        training_config: dict
    ) -> ModelVersion:
        """
        Register a new model version.
        """
        model = ModelVersion(
            name=name,
            version=version,
            model_type=model_type,
            status="experimental",
            model_path=model_path,
            config=config,
            training_config=training_config,
            created_at=datetime.utcnow()
        )

        self.db.add(model)
        self.db.commit()

        return model

    def promote_to_candidate(
        self,
        model_id: int,
        validation_metrics: dict
    ) -> ModelVersion:
        """
        Promote experimental model to candidate.
        Requires passing validation thresholds.
        """
        model = self.get(model_id)

        # Validate metrics meet thresholds
        thresholds = {
            "min_accuracy": 0.52,
            "max_brier": 0.24,
            "min_sample_size": 500
        }

        if validation_metrics["accuracy"] < thresholds["min_accuracy"]:
            raise ValidationError("Accuracy below threshold")

        if validation_metrics["brier_score"] > thresholds["max_brier"]:
            raise ValidationError("Brier score above threshold")

        model.status = "candidate"
        model.validation_metrics = validation_metrics
        model.promoted_at = datetime.utcnow()

        self.db.commit()
        return model
```

---

## 3. Champion / Challenger System

### 3.1 Promotion Criteria

```python
CHAMPION_PROMOTION_RULES = {
    "min_outperformance": 0.02,  # Must beat champion by 2% in key metric
    "min_sample_size": 500,      # Minimum evaluation sample
    "min_evaluation_period": 30, # Days of evaluation
    "max_degradation_allowed": 0.01,  # Can't degrade any metric > 1%
    "required_metrics": ["accuracy", "brier_score", "calibration_error"]
}


def evaluate_challenger(
    champion_id: int,
    challenger_id: int,
    evaluation_period_days: int = 30
) -> PromotionDecision:
    """
    Evaluate if challenger should be promoted.
    """
    champion_metrics = get_model_performance(
        champion_id,
        period_days=evaluation_period_days
    )

    challenger_metrics = get_model_performance(
        challenger_id,
        period_days=evaluation_period_days
    )

    decision = {
        "champion_id": champion_id,
        "challenger_id": challenger_id,
        "promote": False,
        "reasons": []
    }

    # Check all required metrics
    for metric in CHAMPION_PROMOTION_RULES["required_metrics"]:
        champ_val = champion_metrics.get(metric)
        chal_val = challenger_metrics.get(metric)

        if champ_val is None or chal_val is None:
            continue

        # Higher is better for accuracy
        if metric == "accuracy":
            improvement = chal_val - champ_val
            if improvement >= CHAMPION_PROMOTION_RULES["min_outperformance"]:
                decision["reasons"].append(
                    f"{metric}: +{improvement:.2%} improvement"
                )
            elif improvement < -CHAMPION_PROMOTION_RULES["max_degradation_allowed"]:
                decision["reasons"].append(
                    f"{metric}: {improvement:.2%} degradation (exceeds limit)"
                )
                return decision

        # Lower is better for brier, calibration
        else:
            improvement = champ_val - chal_val
            if improvement >= CHAMPION_PROMOTION_RULES["min_outperformance"]:
                decision["reasons"].append(
                    f"{metric}: {improvement:.4f} improvement"
                )
            elif -improvement > CHAMPION_PROMOTION_RULES["max_degradation_allowed"]:
                decision["reasons"].append(
                    f"{metric}: {-improvement:.4f} degradation (exceeds limit)"
                )
                return decision

    # All checks passed
    if len(decision["reasons"]) >= len(CHAMPION_PROMOTION_RULES["required_metrics"]) / 2:
        decision["promote"] = True

    return decision
```

---

## 4. Performance Monitoring

### 4.1 Monitoring Dashboard

```python
def check_model_health(model_id: int) -> dict:
    """
    Check model for performance degradation.
    """
    metrics = get_recent_performance(model_id, days=7)

    thresholds = {
        "brier_increase_alert": 0.02,
        "accuracy_drop_alert": 0.03,
        "calibration_drift_alert": 0.01
    }

    alerts = []

    # Compare to 30-day average
    baseline = get_baseline_performance(model_id, days=30)

    if baseline:
        # Brier score increase
        if metrics.brier_score > baseline.brier_score + thresholds["brier_increase_alert"]:
            alerts.append({
                "type": "brier_increase",
                "message": f"Brier score increased by {metrics.brier_score - baseline.brier_score:.4f}",
                "severity": "high"
            })

        # Accuracy drop
        if metrics.accuracy < baseline.accuracy - thresholds["accuracy_drop_alert"]:
            alerts.append({
                "type": "accuracy_drop",
                "message": f"Accuracy dropped by {baseline.accuracy - metrics.accuracy:.2%}",
                "severity": "high"
            })

    return {
        "model_id": model_id,
        "is_healthy": len(alerts) == 0,
        "alerts": alerts,
        "recommendation": get_health_recommendation(alerts)
    }


def get_health_recommendation(alerts: list) -> str:
    if not alerts:
        return "Model performing within normal parameters"

    severe = [a for a in alerts if a["severity"] == "high"]
    if severe:
        return "URGENT: Review model - significant degradation detected"
    else:
        return "Warning: Minor performance issues - monitor closely"
```

---

## 5. Document History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-08-29 | System | Initial specification |

---

## 6. Related Documents

- [04-PREDICTION-ENGINE-SPEC.md](04-PREDICTION-ENGINE-SPEC.md)
- [08-BACKTESTING-SPEC.md](08-BACKTESTING-SPEC.md)
