"""
Odds and Value Engine

Handles odds processing, fair odds calculation, edge, EV, CLV tracking,
and the PASS/No-Bet engine.
"""
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import logging

logger = logging.getLogger(__name__)


@dataclass
class OddsQuote:
    """A single odds quote from a source."""
    bookmaker: str
    market: str
    selection: str
    decimal_odds: float
    american_odds: Optional[int] = None
    fraction_odds: Optional[str] = None
    timestamp: datetime = field(default_factory=datetime.utcnow)
    odds_type: str = "current"  # 'opening', 'current', 'closing'
    is_closing: bool = False


@dataclass
class OddsSnapshot:
    """Snapshot of odds at a point in time."""
    snapshot_id: str
    fixture_id: str
    market: str
    selection: str

    opening_odds: float = 0.0
    current_odds: float = 0.0
    closing_odds: float = 0.0

    opening_implied_prob: float = 0.0
    closing_implied_prob: float = 0.0

    movement_pct: float = 0.0  # % change from opening to current
    movement_direction: str = ""  # 'shortening', 'drifting', 'stable'

    recorded_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class ValueAnalysis:
    """Analysis of value in a prediction."""
    has_value: bool = False
    edge_pct: float = 0.0           # Model prob - Market implied prob (percentage points)
    expected_value: float = 0.0       # EV per unit stake
    fair_odds: float = 0.0
    market_odds: float = 0.0
    market_implied_prob: float = 0.0
    clv: float = 0.0                # Closing Line Value
    clv_pct: float = 0.0

    # Thresholds
    min_edge_threshold: float = 5.0   # Minimum edge in percentage points
    min_ev_threshold: float = 0.05    # Minimum EV per unit

    # Status
    recommendation: str = "PASS"
    reasons: List[str] = field(default_factory=list)


@dataclass
class CLVRecord:
    """Closing Line Value record for evaluation."""
    prediction_id: str
    fixture_id: str
    market: str
    selection: str

    predicted_probability: float
    predicted_at: datetime

    opening_odds: float
    opening_implied: float

    closing_odds: float
    closing_implied: float

    actual_result: Optional[str] = None  # 'won', 'lost', 'void'
    settled_at: Optional[datetime] = None

    clv: float = 0.0
    clv_pct: float = 0.0

    # Evaluation
    prediction_correct: bool = False


class OddsEngine:
    """
    Process odds data, calculate value, track CLV.
    """

    # Typical bookmaker margins by market
    MARGINS = {
        "match_winner": 0.04,   # ~4% margin (106% book)
        "btts": 0.06,
        "over_2_5": 0.05,
        "corners": 0.08,
        "cards": 0.08,
    }

    def __init__(self, min_edge_pct: float = 5.0, min_ev: float = 0.05):
        self.min_edge_pct = min_edge_pct
        self.min_ev = min_ev

    def decimal_to_implied(self, odds: float) -> float:
        """Convert decimal odds to implied probability."""
        if odds <= 0:
            return 0.0
        return 1 / odds

    def implied_to_decimal(self, prob: float) -> float:
        """Convert probability to decimal odds."""
        if prob <= 0 or prob >= 1:
            return 0.0
        return 1 / prob

    def remove_margin(
        self,
        home_odds: float,
        draw_odds: float,
        away_odds: float
    ) -> Tuple[float, float, float]:
        """
        Remove bookmaker margin to get fair odds.
        Uses proportional method.
        """
        implied = [1/home_odds, 1/draw_odds, 1/away_odds]
        total = sum(implied)
        if total <= 0:
            return home_odds, draw_odds, away_odds

        # Proportional adjustment
        adjusted = [p / total for p in implied]
        fair = [1/a if a > 0 else 0 for a in adjusted]
        return fair[0], fair[1], fair[2]

    def calculate_margin(
        self,
        home_odds: float,
        draw_odds: float,
        away_odds: float
    ) -> float:
        """Calculate bookmaker margin as percentage."""
        implied = 1/home_odds + 1/draw_odds + 1/away_odds
        return (implied - 1) * 100

    def calculate_fair_odds(self, probability: float) -> float:
        """Calculate fair decimal odds from probability."""
        if probability <= 0 or probability > 1:
            return 0.0
        return 1 / probability

    def calculate_edge(
        self,
        model_probability: float,
        market_odds: float
    ) -> Tuple[float, float, float]:
        """
        Calculate edge and EV.

        Returns: (edge_pct, implied_prob, ev_per_unit)
        """
        market_implied = self.decimal_to_implied(market_odds)
        edge_pct = (model_probability - market_implied) * 100
        ev = model_probability * market_odds - 1

        return edge_pct, market_implied, ev

    def analyze_value(
        self,
        model_probability: float,
        market_odds: float,
        closing_odds: Optional[float] = None,
        min_edge: float = None,
        min_ev: float = None
    ) -> ValueAnalysis:
        """
        Complete value analysis for a prediction.
        """
        min_edge = min_edge or self.min_edge_pct
        min_ev = min_ev or self.min_ev

        analysis = ValueAnalysis(
            fair_odds=self.calculate_fair_odds(model_probability),
            market_odds=market_odds,
            market_implied_prob=self.decimal_to_implied(market_odds),
        )

        edge_pct, implied, ev = self.calculate_edge(model_probability, market_odds)
        analysis.edge_pct = edge_pct
        analysis.expected_value = ev

        # CLV calculation
        if closing_odds and closing_odds > 0:
            closing_implied = self.decimal_to_implied(closing_odds)
            # CLV: did the closing line beat our predicted odds?
            # If we predicted at higher odds than closing, that's positive CLV
            if analysis.fair_odds > 0:
                analysis.clv = (closing_odds / analysis.fair_odds) - 1
                analysis.clv_pct = analysis.clv * 100

        # Determine recommendation
        if analysis.edge_pct >= min_edge and analysis.expected_value >= min_ev:
            analysis.has_value = True
            if analysis.edge_pct >= 15:
                analysis.recommendation = "STRONG VALUE"
            elif analysis.edge_pct >= 10:
                analysis.recommendation = "VALUE"
            elif analysis.edge_pct >= 5:
                analysis.recommendation = "MARGINAL VALUE"
        elif analysis.edge_pct >= 0:
            analysis.recommendation = "NO VALUE"
            analysis.reasons.append("Insufficient edge")
        else:
            analysis.recommendation = "NEGATIVE VALUE"
            analysis.reasons.append("Negative edge detected")

        return analysis

    def calculate_clv(
        self,
        prediction_prob: float,
        opening_odds: float,
        closing_odds: float,
        actual_outcome: int  # 1 = win, 0 = lose
    ) -> CLVRecord:
        """
        Calculate Closing Line Value for a settled prediction.
        """
        opening_implied = self.decimal_to_implied(opening_odds)
        closing_implied = self.decimal_to_implied(closing_odds)

        # CLV measures whether the closing line beat our entry
        # Positive CLV means we got better odds than closing
        clv = (opening_odds - closing_odds) / closing_odds if closing_odds > 0 else 0

        # CLV as a percentage
        clv_pct = clv * 100

        return CLVRecord(
            prediction_id="",
            fixture_id="",
            market="",
            selection="",
            predicted_probability=prediction_prob,
            opening_odds=opening_odds,
            opening_implied=opening_implied,
            closing_odds=closing_odds,
            closing_implied=closing_implied,
            clv=clv,
            clv_pct=clv_pct,
        )


class PASSEngine:
    """
    Determines when predictions should be rejected (PASS).
    """

    def __init__(
        self,
        min_confidence: str = "low",
        min_data_quality: str = "c",
        min_edge_pct: float = 5.0,
        max_model_disagreement: float = 0.20,
    ):
        self.min_confidence_levels = {
            "very_low": 1, "low": 2, "medium": 3, "high": 4, "very_high": 5
        }
        self.min_confidence = min_confidence
        self.min_data_quality = min_data_quality
        self.min_edge_pct = min_edge_pct
        self.max_disagreement = max_model_disagreement

        self.min_quality_levels = {
            "insufficient": 1, "d": 2, "c": 3, "b": 4, "a": 5, "a_plus": 6
        }

    def should_pass(
        self,
        confidence_level: str,
        data_quality: str,
        model_disagreement: float,
        edge_pct: float,
        lineup_shock: bool,
        probability_change: float,
        sample_size: int,
        odds_available: bool = True,
        custom_reasons: List[str] = None
    ) -> Tuple[bool, List[str]]:
        """
        Determine if a prediction should be PASSed.

        Returns: (should_pass, reasons)
        """
        reasons = []

        # 1. Data quality check
        quality_level = self.min_quality_levels.get(data_quality, 0)
        min_quality_level = self.min_quality_levels.get(self.min_data_quality, 3)
        if quality_level < min_quality_level:
            reasons.append(
                f"Data quality {data_quality.upper()} below minimum ({self.min_data_quality.upper()})"
            )

        # 2. Confidence check
        conf_level = self.min_confidence_levels.get(confidence_level, 0)
        min_conf_level = self.min_confidence_levels.get(self.min_confidence, 2)
        if conf_level < min_conf_level:
            reasons.append(
                f"Confidence {confidence_level.upper()} below minimum ({self.min_confidence.upper()})"
            )

        # 3. Model disagreement check
        if model_disagreement > self.max_disagreement:
            reasons.append(
                f"Model disagreement {model_disagreement:.1%} exceeds threshold {self.max_disagreement:.1%}"
            )

        # 4. No value check
        if odds_available and edge_pct < self.min_edge_pct:
            reasons.append(
                f"No value: edge {edge_pct:.1f}% below threshold {self.min_edge_pct}%"
            )

        # 5. Lineup shock check
        if lineup_shock and abs(probability_change) > 0.10:
            reasons.append(
                f"Lineup shock: probability changed {probability_change:.1%}"
            )

        # 6. Sample size check
        if sample_size < 5:
            reasons.append(f"Historical sample too small ({sample_size})")

        # 7. Custom reasons
        if custom_reasons:
            reasons.extend(custom_reasons)

        should_pass = len(reasons) > 0
        return should_pass, reasons

    def get_pass_explanation(
        self,
        probability: float,
        selection: str,
        reasons: List[str]
    ) -> str:
        """Generate human-readable PASS explanation."""
        lines = [
            f"Selection: {selection.upper()}",
            f"Probability: {probability:.1%}",
            "",
            "PASS",
            "",
            "Reasons:",
        ]
        for i, reason in enumerate(reasons, 1):
            lines.append(f"  {i}. {reason}")

        lines.extend([
            "",
            "The available evidence does not meet the quality threshold for this prediction.",
            "Reduce confidence or wait for better data."
        ])

        return "\n".join(lines)


class CorrelationEngine:
    """
    Calculate correlations between selections for accumulator optimization.
    """

    # Historical market correlations (approximate)
    MARKET_CORRELATIONS = {
        ("match_winner", "btts"): 0.30,
        ("match_winner", "over_2_5"): 0.35,
        ("btts", "over_2_5"): 0.55,
        ("over_2_5", "corners_over_8_5"): 0.30,
        ("home_win", "home_over_0_5"): 0.70,
        ("away_win", "away_over_0_5"): 0.70,
        ("draw_no_bet", "match_winner"): 0.95,
        ("cards_over_3_5", "fouls_over_25"): 0.45,
    }

    LEAGUE_CORRELATION = 0.15
    SAME_TEAM_CORRELATION = 0.60
    SAME_MATCH_CORRELATION = 0.85

    def get_market_correlation(self, market1: str, market2: str) -> float:
        """Get correlation between two markets."""
        key = tuple(sorted([market1, market2]))
        return self.MARKET_CORRELATIONS.get(key, 0.0)

    def get_combination_correlation(
        self,
        selections: List[Dict]
    ) -> Dict[str, float]:
        """
        Calculate comprehensive correlation for a slip.

        Returns breakdown by type and total.
        """
        if len(selections) < 2:
            return {"total": 0.0, "market": 0.0, "league": 0.0, "same_team": 0.0, "same_match": 0.0}

        correlations = {
            "market": [],
            "league": [],
            "same_team": [],
            "same_match": []
        }

        from itertools import combinations
        for s1, s2 in combinations(selections, 2):
            # Market correlation
            m_corr = self.get_market_correlation(s1.get("market", ""), s2.get("market", ""))
            if m_corr > 0:
                correlations["market"].append(m_corr)

            # League correlation
            if s1.get("league") == s2.get("league"):
                correlations["league"].append(self.LEAGUE_CORRELATION)

            # Same team
            teams1 = {s1.get("home_team"), s1.get("away_team")}
            teams2 = {s2.get("home_team"), s2.get("away_team")}
            if teams1 & teams2:  # Intersection
                correlations["same_team"].append(self.SAME_TEAM_CORRELATION)

            # Same match
            if s1.get("fixture_id") == s2.get("fixture_id"):
                if s1.get("market") != s2.get("market"):
                    correlations["same_match"].append(self.SAME_MATCH_CORRELATION)

        # Calculate averages
        avg = lambda lst: sum(lst) / len(lst) if lst else 0.0

        market_avg = avg(correlations["market"])
        league_avg = avg(correlations["league"])
        team_avg = avg(correlations["same_team"])
        match_avg = avg(correlations["same_match"])

        # Weighted total
        total = (
            market_avg * 0.35 +
            league_avg * 0.15 +
            team_avg * 0.20 +
            match_avg * 0.30
        )

        return {
            "total": round(total, 3),
            "market": round(market_avg, 3),
            "league": round(league_avg, 3),
            "same_team": round(team_avg, 3),
            "same_match": round(match_avg, 3),
            "level": self._correlation_level(total)
        }

    def _correlation_level(self, correlation: float) -> str:
        if correlation >= 0.60:
            return "very_high"
        elif correlation >= 0.40:
            return "high"
        elif correlation >= 0.25:
            return "moderate"
        elif correlation >= 0.15:
            return "low"
        else:
            return "very_low"
