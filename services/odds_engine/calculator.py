"""Football Intelligence - Odds / Value / EV engine"""
from dataclasses import dataclass
from typing import Optional


def implied_probability(decimal_odds: float) -> float:
    if decimal_odds <= 1.0:
        return 0.0
    return 1.0 / decimal_odds


def fair_odds(probability: float) -> float:
    p = max(0.001, min(0.999, probability))
    return round(1.0 / p, 2)


def expected_value(probability: float, decimal_odds: float) -> float:
    return probability * decimal_odds - 1.0


def edge(model_prob: float, decimal_odds: float) -> float:
    return model_prob - implied_probability(decimal_odds)


def remove_margin(odds_list: list[float]) -> list[float]:
    invs = [1.0 / o for o in odds_list if o > 0]
    s = sum(invs)
    if s <= 0:
        return odds_list
    return [round(1.0 / (i / s), 3) for i in invs]


def kelly_fraction(prob: float, decimal_odds: float) -> float:
    if decimal_odds <= 1.0:
        return 0.0
    b = decimal_odds - 1
    q = 1 - prob
    f = (b * prob - q) / b
    return max(0.0, round(f, 4))


@dataclass
class ValueSignal:
    selection: str
    probability: float
    fair_odds: float
    market_odds: float
    edge: float
    ev: float
    kelly: float
    confidence: str
