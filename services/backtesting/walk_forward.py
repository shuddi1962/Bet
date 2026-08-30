"""
Walk-Forward Backtester

Backtesting engine that simulates real-world deployment conditions.
Critical: only uses data available before the match.
"""
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import numpy as np
import logging

logger = logging.getLogger(__name__)


@dataclass
class BacktestMatch:
    """Match data for backtesting."""
    match_id: str
    date: datetime
    home_team: str
    away_team: str
    home_goals: int
    away_goals: int
    competition: str
    season: str
    home_odds: float = 0.0
    draw_odds: float = 0.0
    away_odds: float = 0.0


@dataclass
class BacktestResult:
    """Result of a single backtest prediction."""
    match_id: str
    date: datetime
    predicted_prob: float
    predicted_selection: str
    actual_outcome: str
    correct: bool
    brier_score: float
    log_loss: float

    # Value metrics
    available_odds: float = 0.0
    clv: float = 0.0
    profit: float = 0.0

    # Context
    sample_size_at_prediction: int = 0


@dataclass
class BacktestSummary:
    """Summary of full backtest run."""
    model_name: str
    total_predictions: int
    correct: int
    accuracy: float
    brier_score: float
    log_loss: float
    calibration_error: float

    # ROI
    roi: float
    yield: float
    profit: float
    max_drawdown: float
    clv: float

    # Bucket analysis
    probability_buckets: List[Dict] = field(default_factory=list)

    # By market
    by_market: Dict[str, Dict] = field(default_factory=dict)
    by_league: Dict[str, Dict] = field(default_factory=dict)
    by_confidence: Dict[str, Dict] = field(default_factory=dict)

    # Leakage check
    leakage_detected: bool = False
    leakage_warnings: List[str] = field(default_factory=list)


class WalkForwardBacktester:
    """
    Walk-forward backtester that simulates real-world deployment.

    CRITICAL: Only uses data available before each match.
    Detects look-ahead leakage.
    """

    def __init__(
        self,
        model,
        min_train_size: int = 100,
        retrain_every: int = 50,
        train_window_days: Optional[int] = None,
    ):
        self.model = model
        self.min_train_size = min_train_size
        self.retrain_every = retrain_every
        self.train_window_days = train_window_days

    def run(
        self,
        matches: List[BacktestMatch],
        market: str = "match_winner",
        filter_callable: Optional[Callable] = None
    ) -> BacktestSummary:
        """
        Run walk-forward backtest.

        Args:
            matches: Sorted list of BacktestMatch
            market: Which market to backtest
            filter_callable: Optional filter
        """
        if filter_callable:
            matches = [m for m in matches if filter_callable(m)]

        if not matches:
            return BacktestSummary(
                model_name=getattr(self.model, 'name', 'unknown'),
                total_predictions=0,
                correct=0,
                accuracy=0,
                brier_score=0,
                log_loss=0,
                calibration_error=0,
                roi=0,
                yield=0,
                profit=0,
                max_drawdown=0,
                clv=0,
            )

        sorted_matches = sorted(matches, key=lambda x: x.date)
        results: List[BacktestResult] = []
        train_data: List[BacktestMatch] = []
        bankroll = 1000.0
        peak_bankroll = bankroll
        max_drawdown = 0.0
        stake = 10.0

        for i, match in enumerate(sorted_matches):
            # Build training data (only past matches)
            if self.train_window_days:
                cutoff = match.date - timedelta(days=self.train_window_days)
                train_data = [m for m in sorted_matches[:i] if m.date >= cutoff]
            else:
                train_data = sorted_matches[:i]

            if len(train_data) < self.min_train_size:
                continue

            # Retrain periodically
            if i % self.retrain_every == 0 and hasattr(self.model, 'fit'):
                try:
                    self.model.fit(train_data)
                except Exception as e:
                    logger.error(f"Training error at {i}: {e}")
                    continue

            # Generate prediction
            try:
                prediction = self._predict_match(match, train_data)
            except Exception as e:
                logger.error(f"Prediction error at {i}: {e}")
                continue

            # Actual outcome
            if match.home_goals > match.away_goals:
                actual = "H"
                actual_one_hot = 1
            elif match.home_goals < match.away_goals:
                actual = "A"
                actual_one_hot = 0
            else:
                actual = "D"
                actual_one_hot = 0.5

            # Determine predicted selection
            probs = {
                "H": prediction.get("home_win", 0.33),
                "D": prediction.get("draw", 0.33),
                "A": prediction.get("away_win", 0.33),
            }
            predicted = max(probs.items(), key=lambda x: x[1])
            predicted_prob = probs[actual]

            # Brier score
            brier = sum(
                (probs[o] - (1 if o == actual else 0)) ** 2
                for o in ["H", "D", "A"]
            )

            # Log loss
            eps = 1e-15
            p = max(eps, min(1 - eps, probs[actual]))
            log_loss = -np.log(p)

            # ROI calculation
            available_odds = match.home_odds if actual == "H" else (
                match.draw_odds if actual == "D" else match.away_odds
            )

            clv = 0.0
            profit = 0.0
            if available_odds > 0:
                # Always bet on home win for tracking
                clv = (match.home_odds - available_odds) / available_odds if available_odds > 0 else 0
                if predicted[0] == actual:
                    profit = stake * (available_odds - 1)
                    bankroll += profit
                else:
                    profit = -stake
                    bankroll -= stake

                if bankroll > peak_bankroll:
                    peak_bankroll = bankroll
                drawdown = (peak_bankroll - bankroll) / peak_bankroll
                if drawdown > max_drawdown:
                    max_drawdown = drawdown

            results.append(BacktestResult(
                match_id=match.match_id,
                date=match.date,
                predicted_prob=predicted_prob,
                predicted_selection=predicted[0],
                actual_outcome=actual,
                correct=predicted[0] == actual,
                brier_score=brier,
                log_loss=log_loss,
                available_odds=available_odds,
                clv=clv,
                profit=profit,
                sample_size_at_prediction=len(train_data),
            ))

        # Calculate aggregate metrics
        return self._summarize(results, sorted_matches)

    def _predict_match(self, match: BacktestMatch, train_data: List) -> Dict:
        """Generate prediction for a match using pre-match data only."""
        if hasattr(self.model, 'predict'):
            result = self.model.predict(
                match.home_team,
                match.away_team,
                historical_matches=train_data
            )
            if isinstance(result, dict):
                return result
            return {"home_win": 0.33, "draw": 0.33, "away_win": 0.34}
        return {"home_win": 0.33, "draw": 0.33, "away_win": 0.34}

    def _summarize(
        self,
        results: List[BacktestResult],
        matches: List[BacktestMatch]
    ) -> BacktestSummary:
        """Calculate aggregate metrics."""
        if not results:
            return BacktestSummary(
                model_name="unknown",
                total_predictions=0, correct=0, accuracy=0,
                brier_score=0, log_loss=0, calibration_error=0,
                roi=0, yield=0, profit=0, max_drawdown=0, clv=0
            )

        n = len(results)
        correct = sum(1 for r in results if r.correct)
        accuracy = correct / n

        brier = np.mean([r.brier_score for r in results])
        log_loss = np.mean([r.log_loss for r in results])

        # Calibration (simplified)
        ece = self._calculate_ece(results)

        # ROI
        total_profit = sum(r.profit for r in results)
        total_staked = n * 10
        roi = (total_profit / total_staked) * 100 if total_staked > 0 else 0

        # CLV
        clv = np.mean([r.clv for r in results]) if results else 0

        # Max drawdown (calculate from running P&L)
        cumulative = np.cumsum([r.profit for r in results])
        running_max = np.maximum.accumulate(cumulative)
        drawdowns = (running_max - cumulative) / (1000 + running_max)
        max_dd = drawdowns.max() if len(drawdowns) > 0 else 0

        # Bucket analysis
        buckets = self._probability_buckets(results)

        # Leakage detection
        leakage_warnings = self._check_leakage(results)

        return BacktestSummary(
            model_name=getattr(self.model, 'name', 'unknown'),
            total_predictions=n,
            correct=correct,
            accuracy=round(accuracy, 4),
            brier_score=round(brier, 4),
            log_loss=round(log_loss, 4),
            calibration_error=round(ece, 4),
            roi=round(roi, 2),
            yield=round(roi, 2),
            profit=round(total_profit, 2),
            max_drawdown=round(max_dd * 100, 2),
            clv=round(clv, 4),
            probability_buckets=buckets,
            leakage_detected=len(leakage_warnings) > 0,
            leakage_warnings=leakage_warnings,
        )

    def _calculate_ece(self, results: List[BacktestResult], n_bins: int = 10) -> float:
        """Expected Calibration Error."""
        if not results:
            return 0.0

        probs = np.array([r.predicted_prob for r in results])
        outcomes = np.array([1 if r.correct else 0 for r in results])

        bins = np.linspace(0, 1, n_bins + 1)
        ece = 0.0

        for i in range(n_bins):
            mask = (probs > bins[i]) & (probs <= bins[i + 1])
            if mask.sum() > 0:
                bin_acc = outcomes[mask].mean()
                bin_conf = probs[mask].mean()
                ece += mask.sum() * abs(bin_acc - bin_conf)

        return ece / len(results)

    def _probability_buckets(self, results: List[BacktestResult]) -> List[Dict]:
        """Analyze performance by probability bucket."""
        buckets = []
        bucket_size = 10

        for i in range(10):
            lower = i * bucket_size / 100
            upper = (i + 1) * bucket_size / 100

            bucket_results = [
                r for r in results
                if lower <= r.predicted_prob < upper
            ]

            if bucket_results:
                buckets.append({
                    "range": f"{int(lower*100)}-{int(upper*100)}%",
                    "count": len(bucket_results),
                    "actual_rate": round(sum(1 for r in bucket_results if r.correct) / len(bucket_results), 4),
                    "avg_predicted": round(np.mean([r.predicted_prob for r in bucket_results]), 4),
                })

        return buckets

    def _check_leakage(self, results: List[BacktestResult]) -> List[str]:
        """Detect potential look-ahead leakage."""
        warnings = []

        if not results:
            return warnings

        # Check 1: Suspiciously high accuracy
        accuracy = sum(1 for r in results if r.correct) / len(results)
        if accuracy > 0.75:
            warnings.append(
                f"Accuracy {accuracy:.2%} is unusually high for 1X2 - check for leakage"
            )

        # Check 2: Brier too low
        brier = np.mean([r.brier_score for r in results])
        if brier < 0.10:
            warnings.append(
                f"Brier score {brier:.4f} is suspiciously low - verify model"
            )

        # Check 3: Later predictions much better
        if len(results) > 100:
            early = results[:len(results)//2]
            late = results[len(results)//2:]
            early_acc = sum(1 for r in early if r.correct) / len(early)
            late_acc = sum(1 for r in late if r.correct) / len(late)
            if late_acc > early_acc + 0.15:
                warnings.append(
                    f"Later predictions significantly better ({late_acc:.2%} vs {early_acc:.2%}) - possible temporal leakage"
                )

        return warnings
