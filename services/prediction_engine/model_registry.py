"""
Model Registry and Champion/Challenger System

Manages model versions, performance tracking, and promotion logic.
"""
from typing import Dict, List, Optional
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import logging
import json

logger = logging.getLogger(__name__)


class ModelStatus(Enum):
    EXPERIMENTAL = "experimental"
    CANDIDATE = "candidate"
    PRODUCTION = "production"
    RETIRED = "retired"


@dataclass
class ModelVersion:
    """A specific version of a model."""
    model_id: int
    name: str
    version: str
    model_type: str  # 'elo', 'poisson', 'xgboost', 'lightgbm', 'ensemble'

    # Training
    training_start: Optional[str] = None
    training_end: Optional[str] = None
    training_sample_size: int = 0

    # Configuration
    hyperparameters: Dict = field(default_factory=dict)
    feature_set_version: str = "v1.0.0"

    # Performance (from validation)
    validation_accuracy: float = 0.0
    validation_brier: float = 0.0
    validation_log_loss: float = 0.0

    test_accuracy: float = 0.0
    test_brier: float = 0.0

    # Status
    status: ModelStatus = ModelStatus.EXPERIMENTAL
    is_champion: bool = False

    # Timestamps
    created_at: datetime = field(default_factory=datetime.utcnow)
    promoted_at: Optional[datetime] = None
    retired_at: Optional[datetime] = None

    # Performance tracking
    total_predictions: int = 0
    correct_predictions: int = 0
    running_brier_sum: float = 0.0


@dataclass
class PromotionDecision:
    """Decision on whether to promote challenger to champion."""
    champion_id: int
    challenger_id: int
    promote: bool
    reasons: List[str]
    metrics_comparison: Dict


class ModelRegistry:
    """
    Manages model versions and champion/challenger promotion.
    """

    # Minimum performance thresholds
    MIN_ACCURACY = 0.52
    MAX_BRIER = 0.24
    MIN_OUTPERFORMANCE = 0.02  # Must beat champion by this in key metrics
    MIN_SAMPLE_SIZE = 200

    def __init__(self):
        self.models: Dict[int, ModelVersion] = {}
        self._next_id = 1

    def register(
        self,
        name: str,
        version: str,
        model_type: str,
        hyperparameters: Dict = None,
        feature_set_version: str = "v1.0.0"
    ) -> ModelVersion:
        """Register a new model version (experimental)."""
        model = ModelVersion(
            model_id=self._next_id,
            name=name,
            version=version,
            model_type=model_type,
            hyperparameters=hyperparameters or {},
            feature_set_version=feature_set_version,
            status=ModelStatus.EXPERIMENTAL,
        )
        self.models[model.model_id] = model
        self._next_id += 1
        logger.info(f"Registered model: {name} v{version} (id={model.model_id})")
        return model

    def promote_to_candidate(
        self,
        model_id: int,
        validation_metrics: Dict
    ) -> ModelVersion:
        """Promote experimental to candidate if validation passes."""
        model = self.models.get(model_id)
        if not model:
            raise ValueError(f"Model {model_id} not found")

        # Check thresholds
        if validation_metrics.get("accuracy", 0) < self.MIN_ACCURACY:
            raise ValueError(f"Accuracy {validation_metrics['accuracy']:.2%} below threshold {self.MIN_ACCURACY:.2%}")
        if validation_metrics.get("brier_score", 1) > self.MAX_BRIER:
            raise ValueError(f"Brier {validation_metrics['brier_score']:.4f} above threshold {self.MAX_BRIER:.4f}")

        model.status = ModelStatus.CANDIDATE
        model.validation_accuracy = validation_metrics.get("accuracy", 0)
        model.validation_brier = validation_metrics.get("brier_score", 0)
        model.validation_log_loss = validation_metrics.get("log_loss", 0)
        model.test_accuracy = validation_metrics.get("test_accuracy", 0)
        model.test_brier = validation_metrics.get("test_brier", 0)
        model.promoted_at = datetime.utcnow()

        logger.info(f"Model {model_id} promoted to CANDIDATE")
        return model

    def get_champion(self) -> Optional[ModelVersion]:
        """Get the current champion model."""
        for model in self.models.values():
            if model.is_champion and model.status == ModelStatus.PRODUCTION:
                return model
        return None

    def get_all_production(self) -> List[ModelVersion]:
        """Get all production models."""
        return [
            m for m in self.models.values()
            if m.status == ModelStatus.PRODUCTION
        ]

    def evaluate_challenger(
        self,
        challenger_id: int,
        challenger_metrics: Dict,
        evaluation_period_days: int = 30
    ) -> PromotionDecision:
        """
        Evaluate if challenger should be promoted to champion.
        """
        challenger = self.models.get(challenger_id)
        if not challenger:
            raise ValueError(f"Challenger {challenger_id} not found")

        champion = self.get_champion()
        if not champion:
            # No champion - promote directly
            return PromotionDecision(
                champion_id=-1,
                challenger_id=challenger_id,
                promote=True,
                reasons=["No existing champion"],
                metrics_comparison={}
            )

        # Get champion's recent performance
        champion_metrics = {
            "accuracy": champion.validation_accuracy,
            "brier_score": champion.validation_brier,
            "log_loss": champion.validation_log_loss,
        }

        decision = PromotionDecision(
            champion_id=champion.model_id,
            challenger_id=challenger_id,
            promote=False,
            reasons=[],
            metrics_comparison={
                "champion": champion_metrics,
                "challenger": challenger_metrics,
            }
        )

        improvements = 0
        degradations = 0

        # Check accuracy
        champ_acc = champion_metrics.get("accuracy", 0)
        chal_acc = challenger_metrics.get("accuracy", 0)
        acc_improvement = chal_acc - champ_acc

        if acc_improvement >= self.MIN_OUTPERFORMANCE:
            decision.reasons.append(f"Accuracy improvement: +{acc_improvement:.2%}")
            improvements += 1
        elif acc_improvement < -self.MIN_OUTPERFORMANCE:
            decision.reasons.append(f"Accuracy degradation: {acc_improvement:.2%}")
            degradations += 1

        # Check Brier (lower is better)
        champ_brier = champion_metrics.get("brier_score", 1)
        chal_brier = challenger_metrics.get("brier_score", 1)
        brier_improvement = champ_brier - chal_brier

        if brier_improvement >= 0.01:
            decision.reasons.append(f"Brier improvement: {brier_improvement:.4f}")
            improvements += 1
        elif -brier_improvement > 0.01:
            decision.reasons.append(f"Brier degradation: {-brier_improvement:.4f}")
            degradations += 1

        # Check sample size
        if challenger_metrics.get("sample_size", 0) < self.MIN_SAMPLE_SIZE:
            decision.reasons.append(
                f"Insufficient sample size: {challenger_metrics.get('sample_size', 0)} < {self.MIN_SAMPLE_SIZE}"
            )
            degradations += 1

        # Decision
        decision.promote = (improvements > degradations) and (degradations == 0)

        return decision

    def promote_to_champion(self, model_id: int) -> ModelVersion:
        """Promote a model to champion (replaces existing champion)."""
        model = self.models.get(model_id)
        if not model:
            raise ValueError(f"Model {model_id} not found")

        # Demote existing champion
        for m in self.models.values():
            if m.is_champion and m.model_id != model_id:
                m.is_champion = False
                m.status = ModelStatus.RETIRED
                m.retired_at = datetime.utcnow()
                logger.info(f"Demoted model {m.model_id} to RETIRED")

        # Promote new champion
        model.is_champion = True
        model.status = ModelStatus.PRODUCTION
        if not model.promoted_at:
            model.promoted_at = datetime.utcnow()

        logger.info(f"Model {model_id} promoted to CHAMPION")
        return model

    def record_prediction_result(
        self,
        model_id: int,
        correct: bool,
        brier_score: float
    ):
        """Record a prediction result for performance tracking."""
        model = self.models.get(model_id)
        if not model:
            return

        model.total_predictions += 1
        if correct:
            model.correct_predictions += 1
        model.running_brier_sum += brier_score

    def get_model_performance(self, model_id: int) -> Dict:
        """Get performance metrics for a model."""
        model = self.models.get(model_id)
        if not model or model.total_predictions == 0:
            return {
                "model_id": model_id,
                "total_predictions": 0,
                "accuracy": 0,
                "avg_brier": 0,
            }

        return {
            "model_id": model_id,
            "name": model.name,
            "version": model.version,
            "status": model.status.value,
            "is_champion": model.is_champion,
            "total_predictions": model.total_predictions,
            "accuracy": model.correct_predictions / model.total_predictions,
            "avg_brier": model.running_brier_sum / model.total_predictions,
        }

    def check_model_health(self, model_id: int) -> Dict:
        """Check if a model is showing degradation."""
        model = self.models.get(model_id)
        if not model:
            return {"error": "Model not found"}

        if model.total_predictions < 50:
            return {
                "model_id": model_id,
                "is_healthy": True,
                "alerts": [],
                "recommendation": "Insufficient data for health check",
            }

        current_accuracy = model.correct_predictions / model.total_predictions
        alerts = []

        if current_accuracy < self.MIN_ACCURACY:
            alerts.append({
                "type": "low_accuracy",
                "message": f"Accuracy {current_accuracy:.2%} below {self.MIN_ACCURACY:.2%}",
                "severity": "high"
            })

        avg_brier = model.running_brier_sum / model.total_predictions
        if avg_brier > self.MAX_BRIER:
            alerts.append({
                "type": "high_brier",
                "message": f"Brier {avg_brier:.4f} above {self.MAX_BRIER:.4f}",
                "severity": "high"
            })

        return {
            "model_id": model_id,
            "is_healthy": len(alerts) == 0,
            "alerts": alerts,
            "current_metrics": {
                "accuracy": current_accuracy,
                "avg_brier": avg_brier,
                "total_predictions": model.total_predictions
            },
            "recommendation": "Healthy" if not alerts else "Review alerts"
        }

    def list_models(self) -> List[Dict]:
        """List all models."""
        return [
            {
                "id": m.model_id,
                "name": m.name,
                "version": m.version,
                "type": m.model_type,
                "status": m.status.value,
                "is_champion": m.is_champion,
                "total_predictions": m.total_predictions,
            }
            for m in self.models.values()
        ]
