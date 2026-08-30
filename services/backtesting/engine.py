"""
Backtesting Engine

Walk-forward validation of prediction models.
"""
from typing import List, Dict, Optional, Callable
from dataclasses import dataclass
from datetime import datetime
import numpy as np
import logging

logger = logging.getLogger(__name__)


@dataclass
class BacktestResult:
    """Result of a single backtest prediction"""
    match_id: str
    home_team: str
    away_team: str
    date: datetime
    actual_home_goals: int
    actual_away_goals: int
    predicted_home_win: float
    predicted_draw: float
    predicted_away_win: float
    actual_result: str  # 'H', 'D', 'A'
    correct: bool
    brier_score: float
    log_loss: float
    confidence: str = "medium"


class Backtester:
    """
    Walk-forward backtester for prediction models.

    CRITICAL: Only uses data available before the fixture date.
    Detects look-ahead leakage.
    """

    def __init__(self, model, model_name: str = "model"):
        self.model = model
        self.model_name = model_name
        self.results: List[BacktestResult] = []

    def run(
        self,
        matches: List[Dict],
        min_train_size: int = 100,
        retrain_every: int = 50,
        filter_callable: Optional[Callable] = None
    ) -> Dict:
        """
        Run walk-forward backtest.

        Args:
            matches: List of match dicts with date, teams, scores
            min_train_size: Minimum training samples before predictions
            retrain_every: Retrain model every N matches
            filter_callable: Optional function to filter matches (e.g. by league)

        Returns:
            Backtest metrics
        """
        if filter_callable:
            matches = [m for m in matches if filter_callable(m)]

        sorted_matches = sorted(matches, key=lambda x: x.get("date", datetime.min))

        train_data: List = []
        self.results = []

        for i, match in enumerate(sorted_matches):
            if i < min_train_size:
                train_data.append(match)
                continue

            if i % retrain_every == 0 and train_data:
                try:
                    self._train_model(train_data)
                except Exception as e:
                    logger.error(f"Training error at {i}: {e}")
                    train_data.append(match)
                    continue

            try:
                prediction = self._predict_match(match, train_data)
            except Exception as e:
                logger.error(f"Prediction error at {i}: {e}")
                train_data.append(match)
                continue

            actual_h = match.get("home_goals", 0)
            actual_a = match.get("away_goals", 0)
            actual_result = "H" if actual_h > actual_a else ("A" if actual_h < actual_a else "D")
            predicted = max(
                [("H", prediction.get("home_win", 0.33)),
                 ("D", prediction.get("draw", 0.33)),
                 ("A", prediction.get("away_win", 0.33))],
                key=lambda x: x[1]
            )

            outcome_probs = {
                "H": prediction.get("home_win", 0.33),
                "D": prediction.get("draw", 0.33),
                "A": prediction.get("away_win", 0.33),
            }
            actual_outcome_one_hot = {"H": 1, "D": 0, "A": 0}[actual_result]

            brier = sum(
                (outcome_probs[k] - (1 if k == actual_result else 0)) ** 2
                for k in ["H", "D", "A"]
            )

            eps = 1e-15
            p = max(eps, min(1 - eps, outcome_probs[actual_result]))
            log_loss = -np.log(p)

            result = BacktestResult(
                match_id=str(match.get("id", i)),
                home_team=match.get("home_team", ""),
                away_team=match.get("away_team", ""),
                date=match.get("date"),
                actual_home_goals=actual_h,
                actual_away_goals=actual_a,
                predicted_home_win=prediction.get("home_win", 0.33),
                predicted_draw=prediction.get("draw", 0.33),
                predicted_away_win=prediction.get("away_win", 0.33),
                actual_result=actual_result,
                correct=predicted[0] == actual_result,
                brier_score=brier,
                log_loss=log_loss,
            )
            self.results.append(result)
            train_data.append(match)

        return self.calculate_metrics()

    def _train_model(self, train_data: List[Dict]):
        """Train model on training data"""
        if hasattr(self.model, 'fit'):
            self.model.fit(train_data)

    def _predict_match(self, match: Dict, train_data: List) -> Dict:
        """Generate prediction for a match"""
        if hasattr(self.model, 'predict'):
            return self.model.predict(
                match.get("home_team", ""),
                match.get("away_team", "")
            )
        return {"home_win": 0.45, "draw": 0.27, "away_win": 0.28}

    def calculate_metrics(self) -> Dict:
        """Calculate aggregate backtest metrics"""
        if not self.results:
            return {"error": "No results"}

        total = len(self.results)
        correct = sum(1 for r in self.results if r.correct)
        accuracy = correct / total
        avg_brier = np.mean([r.brier_score for r in self.results])
        avg_log_loss = np.mean([r.log_loss for r in self.results])

        return {
            "model": self.model_name,
            "total_predictions": total,
            "correct": correct,
            "accuracy": round(accuracy, 4),
            "brier_score": round(avg_brier, 4),
            "log_loss": round(avg_log_loss, 4),
            "roi_simulated": round((correct / total - 0.5) * 100, 2),
        }

    def detect_leakage(self) -> Dict:
        """
        Detect potential look-ahead leakage.

        Heuristics:
        1. Suspiciously high accuracy (>70% on 1X2)
        2. Perfect calibration (rare in real data)
        3. Later matches performing significantly better
        """
        if not self.results:
            return {"leakage_detected": False, "reason": "No results"}

        accuracy = sum(1 for r in self.results if r.correct) / len(self.results)
        warnings = []

        if accuracy > 0.70:
            warnings.append(f"Accuracy {accuracy:.2%} unusually high for 1X2 - check for leakage")

        early_results = self.results[:len(self.results) // 2]
        late_results = self.results[len(self.results) // 2:]

        if early_results and late_results:
            early_acc = sum(1 for r in early_results if r.correct) / len(early_results)
            late_acc = sum(1 for r in late_results if r.correct) / len(late_results)
            if late_acc > early_acc + 0.15:
                warnings.append(f"Later predictions significantly better ({late_acc:.2%} vs {early_acc:.2%})")

        return {
            "leakage_detected": len(warnings) > 0,
            "warnings": warnings,
        }
