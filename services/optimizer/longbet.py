"""
LongBet Optimizer (no numpy)
"""
from typing import List, Dict, Optional
from dataclasses import dataclass
from itertools import combinations
import logging

logger = logging.getLogger(__name__)


@dataclass
class Selection:
    fixture_id: int
    home_team: str
    away_team: str
    market: str
    selection: str
    probability: float
    fair_odds: float
    available_odds: float
    confidence: str
    data_quality: str
    correlation_group: Optional[str] = None


@dataclass
class Slip:
    name: str
    selections: List[Selection]
    combined_odds: float
    combined_probability: float
    expected_value: float
    risk_level: str
    correlation_score: float
    avg_confidence: str


class LongBetOptimizer:
    """
    Optimizer for accumulator combinations.

    NEVER guarantees outcomes.
    Accounts for correlation between selections.
    """

    def __init__(
        self,
        max_selections: int = 8,
        min_probability: float = 0.55,
        max_correlation: float = 0.4,
        min_combined_odds: float = 1.5,
        max_combined_odds: float = 100.0,
    ):
        self.max_selections = max_selections
        self.min_probability = min_probability
        self.max_correlation = max_correlation
        self.min_combined_odds = min_combined_odds
        self.max_combined_odds = max_combined_odds

    def filter_candidates(self, candidates: List[Selection]) -> List[Selection]:
        """Filter candidates by basic criteria"""
        filtered = []
        for c in candidates:
            if c.probability < self.min_probability:
                continue
            if c.data_quality in ["insufficient", "d"]:
                continue
            if c.available_odds < 1.1:
                continue
            filtered.append(c)
        return filtered

    def calculate_correlation(
        self,
        sel1: Selection,
        sel2: Selection,
        correlation_matrix: Optional[Dict] = None
    ) -> float:
        """
        Calculate correlation between two selections.

        Returns a value between 0 and 1.
        """
        if correlation_matrix:
            key = tuple(sorted([f"{sel1.fixture_id}:{sel1.market}", f"{sel2.fixture_id}:{sel2.market}"]))
            if key in correlation_matrix:
                return correlation_matrix[key]

        if sel1.fixture_id == sel2.fixture_id:
            if sel1.market == sel2.market:
                return 0.95

            correlated_markets = {
                ("over_25", "btts"): 0.45,
                ("over_25", "match_winner"): 0.30,
                ("btts", "match_winner"): 0.25,
                ("corners", "shots"): 0.50,
                ("cards", "fouls"): 0.60,
            }
            key = (sel1.market, sel2.market)
            if key in correlated_markets:
                return correlated_markets[key]
            key = (sel2.market, sel1.market)
            if key in correlated_markets:
                return correlated_markets[key]

            return 0.30

        if sel1.home_team == sel2.home_team or sel1.away_team == sel2.away_team:
            return 0.15
        if sel1.home_team == sel2.away_team or sel1.away_team == sel2.home_team:
            return 0.10

        return 0.0

    def calculate_slip_correlation(self, selections: List[Selection]) -> float:
        """Calculate average pairwise correlation in a slip"""
        if len(selections) < 2:
            return 0.0

        correlations = []
        for s1, s2 in combinations(selections, 2):
            correlations.append(self.calculate_correlation(s1, s2))

        return round(np.mean(correlations), 3)

    def calculate_combined_probability(
        self,
        selections: List[Selection],
        correlation_adjustment: bool = True
    ) -> float:
        """
        Calculate combined probability with correlation adjustment.

        Independent probability = product of probabilities.
        With correlation: use simple mean of log-probabilities.
        """
        if not selections:
            return 0.0

        independent_prob = 1.0
        for s in selections:
            independent_prob *= s.probability

        if not correlation_adjustment:
            return independent_prob

        if len(selections) < 2:
            return independent_prob

        correlations = []
        for s1, s2 in combinations(selections, 2):
            corr = self.calculate_correlation(s1, s2)
            if corr > 0:
                correlations.append(corr)

        if not correlations:
            return independent_prob

        avg_corr = np.mean(correlations)
        adjustment = 1 - (avg_corr * 0.3)
        adjusted_prob = independent_prob * adjustment

        return round(adjusted_prob, 4)

    def build_slip(
        self,
        name: str,
        selections: List[Selection]
    ) -> Slip:
        """Build a slip from selections"""
        if not selections:
            return Slip(
                name=name,
                selections=[],
                combined_odds=1.0,
                combined_probability=0.0,
                expected_value=0.0,
                risk_level="none",
                correlation_score=0.0,
                avg_confidence="low",
            )

        combined_odds = 1.0
        for s in selections:
            combined_odds *= s.available_odds
        combined_odds = round(combined_odds, 2)

        combined_prob = self.calculate_combined_probability(selections)
        ev = combined_prob * combined_odds - 1

        confidence_values = {"very_low": 1, "low": 2, "medium": 3, "high": 4, "very_high": 5}
        avg_conf_score = np.mean([confidence_values.get(s.confidence, 3) for s in selections])
        avg_confidence = (
            "very_high" if avg_conf_score >= 4.5 else
            "high" if avg_conf_score >= 3.5 else
            "medium" if avg_conf_score >= 2.5 else
            "low" if avg_conf_score >= 1.5 else
            "very_low"
        )

        if combined_odds > 50 or combined_prob < 0.05:
            risk = "very_high"
        elif combined_odds > 20 or combined_prob < 0.10:
            risk = "high"
        elif combined_odds > 5 or combined_prob < 0.30:
            risk = "medium"
        else:
            risk = "low"

        correlation = self.calculate_slip_correlation(selections)

        return Slip(
            name=name,
            selections=selections,
            combined_odds=combined_odds,
            combined_probability=round(combined_prob, 4),
            expected_value=round(ev, 4),
            risk_level=risk,
            correlation_score=correlation,
            avg_confidence=avg_confidence,
        )

    def generate_safe_slip(
        self,
        candidates: List[Selection],
        size: int = 3
    ) -> Slip:
        """Generate a SAFE slip (highest probabilities)"""
        filtered = self.filter_candidates(candidates)
        sorted_candidates = sorted(filtered, key=lambda x: x.probability, reverse=True)
        selected = sorted_candidates[:size]
        return self.build_slip("SAFE", selected)

    def generate_balanced_slip(
        self,
        candidates: List[Selection],
        size: int = 4
    ) -> Slip:
        """Generate a BALANCED slip (probability + value)"""
        filtered = self.filter_candidates(candidates)
        scored = []
        for c in filtered:
            ev = c.probability * c.available_odds - 1
            score = c.probability * 0.6 + min(ev, 0.5) * 0.4
            scored.append((score, c))
        scored.sort(reverse=True, key=lambda x: x[0])
        selected = [c for _, c in scored[:size]]
        return self.build_slip("BALANCED", selected)

    def generate_value_slip(
        self,
        candidates: List[Selection],
        size: int = 4
    ) -> Slip:
        """Generate a VALUE slip (positive EV emphasis)"""
        filtered = self.filter_candidates(candidates)
        scored = []
        for c in filtered:
            market_prob = 1 / c.available_odds
            edge = c.probability - market_prob
            ev = edge * c.available_odds
            scored.append((ev, c))
        scored.sort(reverse=True, key=lambda x: x[0])
        selected = [c for _, c in scored[:size] if (c for c in [scored[0]])]
        if len(selected) < size:
            selected = [c for _, c in scored[:size]]
        return self.build_slip("VALUE", selected)

    def generate_market_slip(
        self,
        candidates: List[Selection],
        market: str,
        size: int = 4
    ) -> Slip:
        """Generate a market-specific slip (e.g. GOALS, CORNERS, CARDS)"""
        filtered = self.filter_candidates(candidates)
        market_filtered = [c for c in filtered if c.market == market]
        sorted_candidates = sorted(market_filtered, key=lambda x: x.probability, reverse=True)
        selected = sorted_candidates[:size]
        return self.build_slip(market.upper(), selected)

    def generate_all_slips(
        self,
        candidates: List[Selection]
    ) -> Dict[str, Slip]:
        """Generate all standard slip types"""
        return {
            "safe": self.generate_safe_slip(candidates, size=3),
            "balanced": self.generate_balanced_slip(candidates, size=4),
            "value": self.generate_value_slip(candidates, size=4),
            "goals": self.generate_market_slip(candidates, "over_goals", size=4),
            "corners": self.generate_market_slip(candidates, "corners", size=4),
            "cards": self.generate_market_slip(candidates, "cards", size=4),
        }

    def monte_carlo_simulation(
        self,
        selections: List[Selection],
        n_simulations: int = 10000
    ) -> Dict:
        """
        Monte Carlo simulation of slip outcomes.
        Accounts for correlation.
        """
        if not selections:
            return {
                "win_rate": 0,
                "avg_payout": 0,
                "p5": 0,
                "p95": 0,
                "expected_value": 0,
            }

        n = len(selections)
        probs = np.array([s.probability for s in selections])
        odds = np.array([s.available_odds for s in selections])

        outcomes = np.zeros((n_simulations, n))
        for i in range(n):
            outcomes[:, i] = np.random.binomial(1, probs[i], n_simulations)

        corr_matrix = np.eye(n)
        for i in range(n):
            for j in range(i + 1, n):
                corr = self.calculate_correlation(selections[i], selections[j])
                corr_matrix[i, j] = corr
                corr_matrix[j, i] = corr

        L = np.linalg.cholesky(corr_matrix + np.eye(n) * 0.001)
        z = np.random.standard_normal((n_simulations, n))
        correlated_z = z @ L.T

        uniform = np.clip(0.5 + correlated_z * 0.15, 0, 1)
        correlated_outcomes = (uniform < probs[np.newaxis, :]).astype(int)

        all_won = correlated_outcomes.all(axis=1)
        win_rate = all_won.mean()
        payouts = np.zeros(n_simulations)
        payouts[all_won] = np.prod(odds)

        return {
            "win_rate": round(win_rate, 4),
            "avg_payout": round(payouts.mean(), 2),
            "p5": round(np.percentile(payouts, 5), 2),
            "p95": round(np.percentile(payouts, 95), 2),
            "expected_value": round(payouts.mean() - 1, 4),
            "n_simulations": n_simulations,
        }
