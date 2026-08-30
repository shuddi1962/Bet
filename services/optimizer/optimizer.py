"""
LongBet Optimizer (no numpy)

Generates accumulator combinations while accounting for correlation.
"""
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import logging
import hashlib
import math

from services.prediction_engine.value_engine import CorrelationEngine
from services.prediction_engine.monte_carlo import MonteCarloSimulator, SimulationConfig

logger = logging.getLogger(__name__)


class SlipType(Enum):
    SAFE = "safe"
    BALANCED = "balanced"
    VALUE = "value"
    GOALS = "goals"
    CORNERS = "corners"
    CARDS = "cards"
    LONGBET = "longbet"
    CUSTOM = "custom"


@dataclass
class Selection:
    """A single selection in a slip."""
    selection_id: str
    fixture_id: str
    home_team: str
    away_team: str
    market: str
    selection: str  # 'home_win', 'yes', 'over_2_5', etc.
    probability: float
    fair_odds: float
    available_odds: float = 0.0
    confidence: str = "medium"
    data_quality: str = "c"
    league: str = ""
    edge: float = 0.0
    expected_value: float = 0.0
    has_value: bool = False

    # Source provenance
    source: str = ""
    model_version: str = "v1.0.0"
    feature_version: str = "v1.0.0"


@dataclass
class Slip:
    """A betting slip/accumulator."""
    slip_id: str
    slip_type: SlipType
    name: str
    selections: List[Selection]

    combined_odds: float = 0.0
    combined_probability: float = 0.0
    combined_probability_independent: float = 0.0
    expected_value: float = 0.0

    # Risk metrics
    risk_level: str = "medium"
    correlation_score: float = 0.0
    correlation_breakdown: Dict[str, float] = field(default_factory=dict)

    # Monte Carlo
    simulation_win_rate: float = 0.0
    simulation_ev: float = 0.0
    simulation_p5: float = 0.0
    simulation_p95: float = 0.0

    # Quality
    avg_confidence: str = "medium"
    avg_data_quality: str = "c"

    # Audit
    warnings: List[str] = field(default_factory=list)
    generated_at: datetime = field(default_factory=datetime.utcnow)
    model_version: str = "v1.0.0"


class LongBetOptimizer:
    """
    Optimizer for accumulator combinations.
    """

    def __init__(
        self,
        max_selections: int = 8,
        min_probability: float = 0.55,
        max_correlation: float = 0.40,
        min_combined_odds: float = 1.5,
        max_combined_odds: float = 100.0,
        min_edge: float = 5.0,
    ):
        self.max_selections = max_selections
        self.min_probability = min_probability
        self.max_correlation = max_correlation
        self.min_combined_odds = min_combined_odds
        self.max_combined_odds = max_combined_odds
        self.min_edge = min_edge

        self.correlation_engine = CorrelationEngine()
        self.simulator = MonteCarloSimulator(
            SimulationConfig(n_simulations=20000, random_seed=42)
        )

    def filter_candidates(
        self,
        candidates: List[Selection],
        min_prob: float = None,
        min_quality: str = "c",
        require_value: bool = False
    ) -> List[Selection]:
        """Filter candidates by basic criteria."""
        min_prob = min_prob or self.min_probability
        quality_order = ["insufficient", "d", "c", "b", "a", "a_plus"]
        min_quality_idx = quality_order.index(min_quality) if min_quality in quality_order else 2

        filtered = []
        for c in candidates:
            if c.probability < min_prob:
                continue
            if quality_order.index(c.data_quality) < min_quality_idx if c.data_quality in quality_order else 2 < min_quality_idx:
                continue
            if c.data_quality in ["insufficient", "d"]:
                continue
            if c.available_odds < 1.1:
                continue
            if require_value and not c.has_value:
                continue
            filtered.append(c)

        return filtered

    def _check_correlation_constraint(
        self,
        selections: List[Selection],
        max_corr: float = None
    ) -> bool:
        """Check if adding selections exceeds correlation threshold."""
        if len(selections) < 2:
            return True

        max_corr = max_corr or self.max_correlation

        sel_dicts = [
            {
                "market": s.market,
                "league": s.league,
                "home_team": s.home_team,
                "away_team": s.away_team,
                "fixture_id": s.fixture_id
            }
            for s in selections
        ]

        correlations = self.correlation_engine.get_combination_correlation(sel_dicts)
        return correlations.get("total", 0) <= max_corr

    def _calculate_combined_probability(
        self,
        selections: List[Selection],
        correlation_adjusted: bool = True
    ) -> float:
        """Calculate combined probability."""
        if not selections:
            return 0.0

        independent = 1.0
        for s in selections:
            independent *= s.probability

        if not correlation_adjusted or len(selections) < 2:
            return independent

        sel_dicts = [
            {
                "market": s.market,
                "league": s.league,
                "home_team": s.home_team,
                "away_team": s.away_team,
                "fixture_id": s.fixture_id
            }
            for s in selections
        ]

        correlations = self.correlation_engine.get_combination_correlation(sel_dicts)
        factor = 1 - (correlations.get("total", 0) * 0.4)
        return independent * factor

    def _build_slip(
        self,
        slip_type: SlipType,
        name: str,
        selections: List[Selection]
    ) -> Slip:
        """Build a slip with all calculated metrics."""
        slip_id = hashlib.md5(
            f"{slip_type.value}_{datetime.utcnow().isoformat()}_{len(selections)}".encode()
        ).hexdigest()[:12]

        combined_odds = 1.0
        for s in selections:
            combined_odds *= s.available_odds
        if not selections:
            combined_odds = 0
        combined_prob_ind = 1.0
        for s in selections:
            combined_prob_ind *= s.probability
        if not selections:
            combined_prob_ind = 0
        combined_prob = self._calculate_combined_probability(selections)
        ev = combined_prob * combined_odds - 1

        # Correlation
        sel_dicts = [
            {
                "market": s.market,
                "league": s.league,
                "home_team": s.home_team,
                "away_team": s.away_team,
                "fixture_id": s.fixture_id
            }
            for s in selections
        ]
        correlations = self.correlation_engine.get_combination_correlation(sel_dicts)

        # Risk level
        if combined_odds > 50 or combined_prob < 0.05:
            risk = "very_high"
        elif combined_odds > 20 or combined_prob < 0.10:
            risk = "high"
        elif combined_odds > 5 or combined_prob < 0.30:
            risk = "medium"
        else:
            risk = "low"

        # Monte Carlo simulation
        sim = self.simulator.simulate_slip(
            [{"probability": s.probability, "odds": s.available_odds} for s in selections],
            correlations,
            combined_odds
        )

        # Average confidence
        conf_scores = {"very_low": 1, "low": 2, "medium": 3, "high": 4, "very_high": 5}
        if selections:
            avg_conf = sum(conf_scores.get(s.confidence, 3) for s in selections) / len(selections)
        else:
            avg_conf = 3
        avg_conf_str = (
            "very_high" if avg_conf >= 4.5 else
            "high" if avg_conf >= 3.5 else
            "medium" if avg_conf >= 2.5 else
            "low" if avg_conf >= 1.5 else
            "very_low"
        )

        # Average data quality
        quality_order = ["insufficient", "d", "c", "b", "a", "a_plus"]
        if selections:
            avg_qual_idx = sum(quality_order.index(s.data_quality) if s.data_quality in quality_order else 2 for s in selections) / len(selections)
        else:
            avg_qual_idx = 2
        avg_qual_str = quality_order[min(int(avg_qual_idx), 5)]

        warnings = []
        if correlations.get("total", 0) > 0.4:
            warnings.append("High correlation between selections")
        if combined_prob < 0.05:
            warnings.append("Very low joint probability")
        if not selections:
            warnings.append("Empty slip")

        return Slip(
            slip_id=slip_id,
            slip_type=slip_type,
            name=name,
            selections=selections,
            combined_odds=round(combined_odds, 2),
            combined_probability=round(combined_prob, 4),
            combined_probability_independent=round(combined_prob_ind, 4),
            expected_value=round(ev, 4),
            risk_level=risk,
            correlation_score=correlations.get("total", 0),
            correlation_breakdown=correlations,
            simulation_win_rate=sim.win_rate,
            simulation_ev=sim.expected_value,
            simulation_p5=sim.p5_payout,
            simulation_p95=sim.p95_payout,
            avg_confidence=avg_conf_str,
            avg_data_quality=avg_qual_str,
            warnings=warnings,
        )

    def generate_safe_slip(
        self,
        candidates: List[Selection],
        size: int = 3
    ) -> Slip:
        """Generate SAFE slip - highest probabilities."""
        filtered = self.filter_candidates(candidates, min_prob=0.65, min_quality="c")
        sorted_cands = sorted(filtered, key=lambda x: x.probability, reverse=True)

        selected = []
        for c in sorted_cands:
            if len(selected) >= size:
                break
            if self._check_correlation_constraint(selected + [c]):
                selected.append(c)

        return self._build_slip(SlipType.SAFE, "SAFE - High Probability", selected)

    def generate_balanced_slip(
        self,
        candidates: List[Selection],
        size: int = 4
    ) -> Slip:
        """Generate BALANCED slip - probability + value balance."""
        filtered = self.filter_candidates(candidates, min_prob=0.60, min_quality="c")

        # Score: probability * 0.6 + edge * 0.4
        scored = []
        for c in filtered:
            score = c.probability * 0.6 + min(c.edge / 20, 1) * 0.4
            scored.append((score, c))
        scored.sort(reverse=True)

        selected = []
        for _, c in scored:
            if len(selected) >= size:
                break
            if self._check_correlation_constraint(selected + [c]):
                selected.append(c)

        return self._build_slip(SlipType.BALANCED, "BALANCED - Probability + Value", selected)

    def generate_value_slip(
        self,
        candidates: List[Selection],
        size: int = 4
    ) -> Slip:
        """Generate VALUE slip - positive EV focus."""
        filtered = self.filter_candidates(candidates, min_prob=0.55, min_quality="b", require_value=True)
        # Sort by EV
        filtered.sort(key=lambda x: x.expected_value, reverse=True)

        selected = []
        for c in filtered:
            if len(selected) >= size:
                break
            if self._check_correlation_constraint(selected + [c], max_corr=0.45):
                selected.append(c)

        return self._build_slip(SlipType.VALUE, "VALUE - Positive Expected Value", selected)

    def generate_market_slip(
        self,
        candidates: List[Selection],
        market: str,
        size: int = 4
    ) -> Slip:
        """Generate market-specific slip (GOALS, CORNERS, CARDS)."""
        filtered = self.filter_candidates(candidates, min_prob=0.60, min_quality="c")
        market_filtered = [c for c in filtered if c.market == market]
        market_filtered.sort(key=lambda x: x.probability, reverse=True)

        selected = []
        for c in market_filtered:
            if len(selected) >= size:
                break
            if self._check_correlation_constraint(selected + [c]):
                selected.append(c)

        name_map = {
            "over_goals": "GOALS - Over/Under Markets",
            "btts": "GOALS - Both Teams To Score",
            "corners": "CORNERS",
            "cards": "CARDS",
        }
        name = name_map.get(market, market.upper())
        slip_type = SlipType.GOALS if market in ["over_goals", "btts"] else (
            SlipType.CORNERS if market == "corners" else SlipType.CARDS
        )

        return self._build_slip(slip_type, name, selected)

    def generate_longbet_slip(
        self,
        candidates: List[Selection],
        target_odds: tuple = (5.0, 50.0),
        max_size: int = 8
    ) -> Slip:
        """Generate optimized LongBet slip via greedy selection."""
        filtered = self.filter_candidates(candidates, min_prob=0.55, min_quality="c")

        # Score candidates for longbet
        scored = []
        for c in filtered:
            # Higher score for high probability but allow some risk
            ev_bonus = min(c.expected_value, 0.5) * 0.3
            prob_score = c.probability * 0.7
            score = prob_score + ev_bonus
            scored.append((score, c))
        scored.sort(reverse=True)

        # Greedy selection with target odds range
        selected = []
        combined_odds = 1.0

        for _, c in scored:
            if len(selected) >= max_size:
                break

            new_odds = combined_odds * c.available_odds

            # Don't overshoot target
            if new_odds > target_odds[1]:
                continue
            if new_odds < target_odds[0] and len(selected) < 2:
                continue

            # Check correlation
            if not self._check_correlation_constraint(selected + [c]):
                continue

            selected.append(c)
            combined_odds = new_odds

        return self._build_slip(SlipType.LONGBET, "LONGBET - Optimized Combination", selected)

    def generate_all_slips(
        self,
        candidates: List[Selection]
    ) -> Dict[str, Slip]:
        """Generate all standard slip types."""
        return {
            "safe": self.generate_safe_slip(candidates, size=3),
            "balanced": self.generate_balanced_slip(candidates, size=4),
            "value": self.generate_value_slip(candidates, size=4),
            "goals": self.generate_market_slip(candidates, "over_goals", size=4),
            "btts": self.generate_market_slip(candidates, "btts", size=4),
            "corners": self.generate_market_slip(candidates, "corners", size=4),
            "cards": self.generate_market_slip(candidates, "cards", size=4),
            "longbet": self.generate_longbet_slip(candidates, size=6),
        }

    def slip_to_dict(self, slip: Slip) -> Dict:
        """Convert slip to JSON-serializable dict."""
        return {
            "slip_id": slip.slip_id,
            "name": slip.name,
            "type": slip.slip_type.value,
            "n_selections": len(slip.selections),
            "combined_odds": slip.combined_odds,
            "combined_probability": slip.combined_probability,
            "expected_value": slip.expected_value,
            "risk_level": slip.risk_level,
            "correlation_score": slip.correlation_score,
            "correlation_breakdown": slip.correlation_breakdown,
            "simulation": {
                "win_rate": slip.simulation_win_rate,
                "expected_value": slip.simulation_ev,
                "p5": slip.simulation_p5,
                "p95": slip.simulation_p95,
            },
            "avg_confidence": slip.avg_confidence,
            "avg_data_quality": slip.avg_data_quality,
            "warnings": slip.warnings,
            "selections": [
                {
                    "fixture_id": s.fixture_id,
                    "match": f"{s.home_team} vs {s.away_team}",
                    "market": s.market,
                    "selection": s.selection,
                    "probability": round(s.probability * 100, 1),
                    "odds": s.available_odds,
                    "fair_odds": round(s.fair_odds, 2),
                    "edge": round(s.edge, 2),
                    "confidence": s.confidence,
                    "data_quality": s.data_quality,
                }
                for s in slip.selections
            ]
        }
