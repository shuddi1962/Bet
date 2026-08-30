"""
Unit tests for probability calculations
"""
import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent / "services" / "prediction_engine"))

from probabilities import (
    probability_to_odds,
    odds_to_probability,
    calculate_ev,
    calculate_edge,
    calculate_brier_score,
    calculate_log_loss,
    confidence_level,
    data_quality_score,
    ProbabilityValidator,
    market_margin,
)


class TestProbabilityToOdds:
    def test_even_money(self):
        assert probability_to_odds(0.5) == 2.0

    def test_favorite(self):
        assert probability_to_odds(0.7) == pytest.approx(1.43, 0.01)

    def test_underdog(self):
        assert probability_to_odds(0.2) == 5.0

    def test_invalid_zero(self):
        with pytest.raises(ValueError):
            probability_to_odds(0)

    def test_invalid_over_one(self):
        with pytest.raises(ValueError):
            probability_to_odds(1.5)

    def test_with_margin(self):
        odds_with_margin = probability_to_odds(0.5, margin=0.05)
        assert odds_with_margin == 1.9


class TestOddsToProbability:
    def test_even_money(self):
        assert odds_to_probability(2.0) == 0.5

    def test_favorite(self):
        assert odds_to_probability(1.5) == pytest.approx(0.6667, 0.001)

    def test_invalid_odds(self):
        with pytest.raises(ValueError):
            odds_to_probability(0)


class TestExpectedValue:
    def test_positive_ev(self):
        ev = calculate_ev(0.6, 2.0)
        assert ev == 0.2

    def test_negative_ev(self):
        ev = calculate_ev(0.4, 2.0)
        assert ev == -0.2

    def test_zero_ev(self):
        ev = calculate_ev(0.5, 2.0)
        assert ev == 0.0

    def test_with_stake(self):
        ev = calculate_ev(0.6, 2.0, stake=10.0)
        assert ev == 2.0


class TestEdge:
    def test_positive_edge(self):
        assert calculate_edge(0.7, 0.6) == 10.0

    def test_negative_edge(self):
        assert calculate_edge(0.5, 0.6) == -10.0

    def test_no_edge(self):
        assert calculate_edge(0.5, 0.5) == 0.0


class TestBrierScore:
    def test_perfect_prediction(self):
        assert calculate_brier_score(1.0, 1) == 0.0
        assert calculate_brier_score(0.0, 0) == 0.0

    def test_worst_prediction(self):
        assert calculate_brier_score(1.0, 0) == 1.0
        assert calculate_brier_score(0.0, 1) == 1.0

    def test_half_error(self):
        assert calculate_brier_score(0.7, 1) == pytest.approx(0.09, 0.01)


class TestLogLoss:
    def test_perfect_prediction(self):
        assert calculate_log_loss(0.99, 1) < 0.02

    def test_worst_prediction(self):
        assert calculate_log_loss(0.01, 1) > 4.0

    def test_zero_prob_handled(self):
        loss = calculate_log_loss(0.0, 1)
        assert loss > 0


class TestConfidenceLevel:
    def test_high_data_high_prob(self):
        result = confidence_level(0.8, "a")
        assert result in ["high", "very_high"]

    def test_low_data_medium_prob(self):
        result = confidence_level(0.5, "c")
        assert result in ["low", "medium"]

    def test_insufficient_data(self):
        assert confidence_level(0.8, "insufficient") == "very_low"


class TestDataQualityScore:
    def test_excellent(self):
        result = data_quality_score(source_count=3, completeness=1.0, freshness_days=1, sample_size=100)
        assert result in ["a", "a_plus"]

    def test_poor(self):
        result = data_quality_score(source_count=1, completeness=0.3, freshness_days=30, sample_size=5)
        assert result in ["d", "insufficient"]


class TestProbabilityValidator:
    def test_valid(self):
        assert ProbabilityValidator.is_valid(0.5)
        assert ProbabilityValidator.is_valid(0.0)
        assert ProbabilityValidator.is_valid(1.0)

    def test_invalid(self):
        assert not ProbabilityValidator.is_valid(-0.1)
        assert not ProbabilityValidator.is_valid(1.1)

    def test_1x2_valid(self):
        assert ProbabilityValidator.validate_1x2(0.5, 0.25, 0.25)

    def test_1x2_invalid(self):
        assert not ProbabilityValidator.validate_1x2(0.6, 0.3, 0.3)

    def test_odds_valid(self):
        assert ProbabilityValidator.validate_odds(2.0)
        assert ProbabilityValidator.validate_odds(1.01)

    def test_odds_invalid(self):
        assert not ProbabilityValidator.validate_odds(0.5)
        assert not ProbabilityValidator.validate_odds(0)


class TestMarketMargin:
    def test_no_margin(self):
        margin = market_margin(3.0, 3.0, 3.0)
        assert margin == pytest.approx(0.0, 0.01)

    def test_typical_margin(self):
        margin = market_margin(1.9, 3.5, 4.5)
        assert 0 < margin < 15
