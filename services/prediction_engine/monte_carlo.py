"""
Monte Carlo Simulator for Slip Probability (no numpy/scipy)
"""
import math
import random
from typing import Dict, List, Optional
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


@dataclass
class SimulationConfig:
    n_simulations: int = 10000
    correlation_strength: float = 0.3
    random_seed: Optional[int] = None


@dataclass
class SimulationResult:
    win_rate: float
    avg_payout: float
    p5_payout: float
    p25_payout: float
    p50_payout: float
    p75_payout: float
    p95_payout: float
    expected_value: float
    roi_percent: float
    n_simulations: int
    combined_odds: float
    joint_probability_independent: float
    joint_probability_adjusted: float


def _std_normal_cdf(x: float) -> float:
    """Cumulative distribution function for standard normal."""
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def _std_normal_sample() -> float:
    """Box-Muller transform for standard normal sample."""
    u1 = max(1e-12, random.random())
    u2 = random.random()
    return math.sqrt(-2.0 * math.log(u1)) * math.cos(2.0 * math.pi * u2)


def _cholesky_2d(corr: List[List[float]]) -> List[List[float]]:
    """Cholesky decomposition of positive definite matrix."""
    n = len(corr)
    L = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1):
            s = sum(L[i][k] * L[j][k] for k in range(j))
            if i == j:
                val = corr[i][i] - s
                L[i][j] = math.sqrt(max(val, 1e-10))
            else:
                if L[j][j] > 1e-10:
                    L[i][j] = (corr[i][j] - s) / L[j][j]
                else:
                    L[i][j] = 0.0
    return L


class MonteCarloSimulator:
    """Run Monte Carlo simulations for slip outcomes."""

    def __init__(self, config: Optional[SimulationConfig] = None):
        self.config = config or SimulationConfig()

    def simulate_slip(self, selections: List[Dict], correlations: Dict[str, float], combined_odds: float = None) -> SimulationResult:
        n = len(selections)
        if n == 0:
            return SimulationResult(0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0)

        if self.config.random_seed is not None:
            random.seed(self.config.random_seed)

        probs = [float(s["probability"]) for s in selections]

        if combined_odds is None:
            if selections and "odds" in selections[0]:
                combined_odds = 1.0
                for s in selections:
                    combined_odds *= float(s["odds"])
            else:
                combined_odds = 0

        independent_prob = 1.0
        for p in probs:
            independent_prob *= p

        total_corr = correlations.get("total", 0) if isinstance(correlations, dict) else 0
        correlation_factor = 1.0 - (total_corr * 0.4)
        adjusted_prob = independent_prob * correlation_factor

        n_sims = min(self.config.n_simulations, 20000)  # cap for speed

        # Independent outcomes
        all_won = 0
        payouts = []

        # Build correlation matrix (Gaussian copula)
        corr_strength = min(total_corr, 0.8)
        corr_matrix = [[1.0 if i == j else corr_strength for j in range(n)] for i in range(n)]
        L = _cholesky_2d(corr_matrix)

        for _ in range(n_sims):
            # Generate correlated standard normals
            z_indep = [_std_normal_sample() for _ in range(n)]
            z_corr = [0.0] * n
            for i in range(n):
                for j in range(n):
                    z_corr[i] += L[i][j] * z_indep[j]
            # Convert to uniform via normal CDF
            uniform = [_std_normal_cdf(z_corr[i]) for i in range(n)]
            # Determine wins
            won = all(uniform[i] < probs[i] for i in range(n))
            if won:
                all_won += 1
                payouts.append(combined_odds)
            else:
                payouts.append(0.0)

        win_rate = all_won / n_sims
        avg_payout = sum(payouts) / n_sims
        sorted_payouts = sorted(payouts)
        def percentile(p):
            idx = int(p * len(sorted_payouts))
            return sorted_payouts[min(idx, len(sorted_payouts) - 1)]

        return SimulationResult(
            win_rate=round(win_rate, 4),
            avg_payout=round(avg_payout, 2),
            p5_payout=round(percentile(0.05), 2),
            p25_payout=round(percentile(0.25), 2),
            p50_payout=round(percentile(0.50), 2),
            p75_payout=round(percentile(0.75), 2),
            p95_payout=round(percentile(0.95), 2),
            expected_value=round(avg_payout - 1, 4),
            roi_percent=round((avg_payout - 1) * 100, 2),
            n_simulations=n_sims,
            combined_odds=round(combined_odds, 2),
            joint_probability_independent=round(independent_prob, 4),
            joint_probability_adjusted=round(adjusted_prob, 4),
        )


class DataFreshnessTracker:
    MAX_AGES = {
        "odds": 30, "lineups": 180, "injuries": 2880, "fixtures": 2880,
        "results": 240, "statistics": 240, "referee": 4320,
    }

    def calculate_freshness(self, last_updated, data_type, fixture_kickoff=None):
        from datetime import datetime, timezone
        if last_updated is None:
            return {"score": 0, "level": "missing", "age_minutes": None, "max_age_minutes": self.MAX_AGES.get(data_type, 60)}
        now = datetime.now(timezone.utc)
        if last_updated.tzinfo is None:
            last_updated = last_updated.replace(tzinfo=timezone.utc)
        age_minutes = (now - last_updated).total_seconds() / 60
        max_age = self.MAX_AGES.get(data_type, 60)
        if fixture_kickoff:
            if fixture_kickoff.tzinfo is None:
                fixture_kickoff = fixture_kickoff.replace(tzinfo=timezone.utc)
            minutes_to_kickoff = (fixture_kickoff - now).total_seconds() / 60
            if minutes_to_kickoff < age_minutes:
                age_minutes = minutes_to_kickoff
        ratio = age_minutes / max_age
        if ratio <= 0.25:
            score, level = 100, "excellent"
        elif ratio <= 0.50:
            score, level = 85, "good"
        elif ratio <= 0.75:
            score, level = 70, "acceptable"
        elif ratio <= 1.0:
            score, level = 50, "stale"
        elif ratio <= 2.0:
            score, level = 25, "very_stale"
        else:
            score, level = 10, "expired"
        return {"score": score, "level": level, "age_minutes": round(age_minutes, 1), "max_age_minutes": max_age}

    def calculate_fixture_freshness(self, fixture_id, data_timestamps, fixture_kickoff=None):
        scores, levels = {}, {}
        oldest, oldest_age = None, 0
        for data_type, timestamp in data_timestamps.items():
            if timestamp is None:
                scores[data_type] = 0
                levels[data_type] = "missing"
                continue
            r = self.calculate_freshness(timestamp, data_type, fixture_kickoff)
            scores[data_type] = r["score"]
            levels[data_type] = r["level"]
            if r["age_minutes"] and r["age_minutes"] > oldest_age:
                oldest_age = r["age_minutes"]
                oldest = data_type
        valid = [s for s in scores.values() if s > 0]
        overall = sum(valid) / len(valid) if valid else 0
        return {
            "fixture_id": fixture_id,
            "overall_score": round(overall, 1),
            "oldest_data_type": oldest,
            "oldest_data_age_minutes": round(oldest_age, 1) if oldest else None,
            "by_type": levels,
            "scores": scores,
        }
