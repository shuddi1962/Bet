"""
Probability Calculations and Utilities (no numpy)
"""
import math
from typing import Dict, Optional


def probability_to_odds(probability: float, margin: float = 0.0) -> float:
    """Convert probability to decimal odds"""
    if probability <= 0 or probability > 1:
        raise ValueError(f"Invalid probability: {probability}")
    fair_odds = 1 / probability
    return round(fair_odds * (1 - margin), 2)


def odds_to_probability(odds: float) -> float:
    """Convert decimal odds to probability"""
    if odds <= 0:
        raise ValueError(f"Invalid odds: {odds}")
    return 1 / odds


def calculate_ev(probability: float, odds: float, stake: float = 1.0) -> float:
    """Calculate expected value"""
    win_prob = probability * odds - (1 - probability)
    return round(win_prob * stake, 4)


def calculate_edge(model_prob: float, market_prob: float) -> float:
    """Calculate edge in percentage points"""
    return round((model_prob - market_prob) * 100, 2)


def implied_probability_from_odds(odds: float) -> float:
    """Calculate implied probability from decimal odds"""
    if odds <= 1:
        return 0.0
    return round(1 / odds, 4)


def normalize_probabilities(probs: Dict[str, float]) -> Dict[str, float]:
    """Normalize probabilities to sum to 1.0"""
    total = sum(probs.values())
    if total == 0:
        return probs
    return {k: round(v / total, 4) for k, v in probs.items()}


def calculate_brier_score(predicted_prob: float, actual_outcome: int) -> float:
    """Calculate Brier score (lower is better)"""
    return round((predicted_prob - actual_outcome) ** 2, 6)


def calculate_log_loss(predicted_prob: float, actual_outcome: int, eps: float = 1e-15) -> float:
    """Calculate log loss (lower is better)"""
    p = max(eps, min(1 - eps, predicted_prob))
    return round(-(actual_outcome * math.log(p) + (1 - actual_outcome) * math.log(1 - p)), 6)


def calibrate_probability(raw_prob: float, calibration_factor: float = 1.0) -> float:
    """Simple linear probability calibration"""
    calibrated = raw_prob * calibration_factor
    return round(max(0.0, min(1.0, calibrated)), 4)


def confidence_level(probability: float, data_quality: str) -> str:
    """Determine confidence level based on probability and data quality"""
    if data_quality in ["insufficient", "d"]:
        return "very_low"
    if data_quality == "c":
        if probability > 0.75 or probability < 0.25:
            return "medium"
        return "low"
    if data_quality == "b":
        if probability > 0.80 or probability < 0.20:
            return "high"
        return "medium"
    if data_quality in ["a", "a_plus"]:
        if probability > 0.85 or probability < 0.15:
            return "very_high"
        elif probability > 0.70 or probability < 0.30:
            return "high"
        return "medium"
    return "low"


def data_quality_score(source_count: int, completeness: float, freshness_days: float, sample_size: int) -> str:
    """Determine data quality label"""
    score = 0
    score += min(source_count, 3)
    score += completeness * 3
    score += max(0, (7 - freshness_days)) if freshness_days < 7 else 0
    score += min(sample_size // 10, 3)
    if score >= 9:
        return "a_plus"
    elif score >= 7:
        return "a"
    elif score >= 5:
        return "b"
    elif score >= 3:
        return "c"
    elif score >= 1:
        return "d"
    return "insufficient"


class ProbabilityValidator:
    """Validate probability calculations"""

    @staticmethod
    def is_valid(prob: float) -> bool:
        return 0 <= prob <= 1

    @staticmethod
    def validate_1x2(home: float, draw: float, away: float, tolerance: float = 0.02) -> bool:
        total = home + draw + away
        return abs(total - 1.0) <= tolerance

    @staticmethod
    def validate_odds(odds: float) -> bool:
        return odds > 1.0


def market_margin(home_odds: float, draw_odds: float, away_odds: float) -> float:
    """Calculate bookmaker margin"""
    implied = (1 / home_odds) + (1 / draw_odds) + (1 / away_odds)
    return round((implied - 1) * 100, 2)


def fair_odds_from_margin(decimal_odds: float, margin_percent: float) -> float:
    """Remove margin from odds to get fair odds"""
    return decimal_odds * (1 - margin_percent / 100)
