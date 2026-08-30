"""
Odds Engine

Calculates fair odds, implied probabilities, edge, and expected value.
"""
from typing import Dict, List, Optional
from dataclasses import dataclass
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


@dataclass
class OddsQuote:
    bookmaker: str
    market: str
    selection: str
    decimal_odds: float
    timestamp: datetime
    opening_odds: Optional[float] = None
    is_closing: bool = False


@dataclass
class ValueBet:
    selection: str
    model_probability: float
    market_probability: float
    fair_odds: float
    available_odds: float
    edge: float  # percentage points
    expected_value: float
    bookmaker: str
    confidence: str


class OddsEngine:
    """Process odds data and identify value"""

    def implied_probability(self, decimal_odds: float) -> float:
        """Convert decimal odds to implied probability"""
        if decimal_odds <= 1:
            return 0.0
        return 1 / decimal_odds

    def remove_margin(self, odds: List[float]) -> List[float]:
        """Remove bookmaker margin (proportional method)"""
        implied = [self.implied_probability(o) for o in odds]
        total = sum(implied)
        if total == 0:
            return implied
        return [p / total for p in implied]

    def market_margin(self, odds: List[float]) -> float:
        """Calculate bookmaker margin as percentage"""
        implied_sum = sum(self.implied_probability(o) for o in odds)
        return (implied_sum - 1) * 100

    def fair_odds(self, probability: float) -> float:
        """Calculate fair odds from probability"""
        if probability <= 0 or probability > 1:
            raise ValueError(f"Invalid probability: {probability}")
        return 1 / probability

    def calculate_edge(
        self,
        model_prob: float,
        market_prob: float
    ) -> float:
        """Calculate edge in percentage points"""
        return (model_prob - market_prob) * 100

    def calculate_expected_value(
        self,
        model_prob: float,
        decimal_odds: float,
        stake: float = 1.0
    ) -> float:
        """Calculate expected value for a bet"""
        return (model_prob * decimal_odds - 1) * stake

    def is_value_bet(
        self,
        model_prob: float,
        decimal_odds: float,
        min_edge: float = 5.0
    ) -> bool:
        """Determine if a bet has positive value"""
        market_prob = self.implied_probability(decimal_odds)
        edge = self.calculate_edge(model_prob, market_prob)
        return edge >= min_edge

    def find_value_bets(
        self,
        predictions: List[Dict],
        odds_data: List[OddsQuote],
        min_edge: float = 5.0,
        min_probability: float = 0.55
    ) -> List[ValueBet]:
        """
        Find value bets from predictions and odds data.

        Args:
            predictions: List of {fixture_id, market, selection, probability}
            odds_data: List of OddsQuote objects
            min_edge: Minimum edge percentage
            min_probability: Minimum model probability
        """
        value_bets = []

        for pred in predictions:
            if pred.get("probability", 0) < min_probability:
                continue

            matching_odds = [
                o for o in odds_data
                if o.market == pred.get("market") and o.selection == pred.get("selection")
            ]

            for odds in matching_odds:
                market_prob = self.implied_probability(odds.decimal_odds)
                edge = self.calculate_edge(pred["probability"], market_prob)
                ev = self.calculate_expected_value(pred["probability"], odds.decimal_odds)

                if edge >= min_edge and ev > 0:
                    value_bets.append(ValueBet(
                        selection=pred["selection"],
                        model_probability=pred["probability"],
                        market_probability=market_prob,
                        fair_odds=self.fair_odds(pred["probability"]),
                        available_odds=odds.decimal_odds,
                        edge=round(edge, 2),
                        expected_value=round(ev, 4),
                        bookmaker=odds.bookmaker,
                        confidence=pred.get("confidence", "medium"),
                    ))

        return sorted(value_bets, key=lambda x: x.expected_value, reverse=True)

    def track_odds_movement(
        self,
        opening_odds: float,
        current_odds: float,
        closing_odds: Optional[float] = None
    ) -> Dict:
        """Track and analyze odds movement"""
        movement = current_odds - opening_odds
        movement_pct = (movement / opening_odds) * 100 if opening_odds else 0

        clv = None
        if closing_odds:
            clv = (closing_odds - current_odds) / current_odds * 100

        return {
            "opening_odds": opening_odds,
            "current_odds": current_odds,
            "movement": round(movement, 3),
            "movement_pct": round(movement_pct, 2),
            "direction": "shortening" if movement < 0 else "drifting",
            "clv": round(clv, 2) if clv is not None else None,
        }


def american_to_decimal(american_odds: int) -> float:
    """Convert American odds to decimal"""
    if american_odds >= 100:
        return 1 + (american_odds / 100)
    elif american_odds <= -100:
        return 1 - (100 / american_odds)
    raise ValueError(f"Invalid American odds: {american_odds}")


def fractional_to_decimal(fractional_odds: str) -> float:
    """Convert fractional odds (e.g. '5/2') to decimal"""
    parts = fractional_odds.split("/")
    if len(parts) != 2:
        raise ValueError(f"Invalid fractional odds: {fractional_odds}")
    numerator, denominator = float(parts[0]), float(parts[1])
    if denominator == 0:
        raise ValueError("Denominator cannot be zero")
    return round(1 + (numerator / denominator), 3)
