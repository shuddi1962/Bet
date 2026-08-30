"""
Model validation tests - critical mathematical tests
"""
import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent / "services" / "prediction_engine"))

from probabilities import (
    probability_to_odds,
    calculate_ev,
    calculate_brier_score,
    calculate_log_loss,
    ProbabilityValidator
)


class TestProbabilityBounds:
    def test_all_probabilities_in_bounds(self):
        for p in [0.0, 0.1, 0.3, 0.5, 0.7, 0.9, 1.0]:
            assert ProbabilityValidator.is_valid(p)

    def test_odds_always_above_one(self):
        for p in [0.1, 0.3, 0.5, 0.7, 0.9]:
            odds = probability_to_odds(p)
            assert odds > 1.0


class TestEVMathematics:
    def test_ev_formula(self):
        p = 0.6
        odds = 2.0
        expected_ev = p * odds - 1
        actual_ev = calculate_ev(p, odds)
        assert actual_ev == expected_ev

    def test_ev_with_stake(self):
        ev = calculate_ev(0.5, 3.0, stake=100)
        assert ev == 50.0


class TestCalibrationMath:
    def test_brier_score_symmetric(self):
        b1 = calculate_brier_score(0.7, 1)
        b2 = calculate_brier_score(0.3, 0)
        assert b1 == b2

    def test_brier_increases_with_error(self):
        small = calculate_brier_score(0.55, 1)
        large = calculate_brier_score(0.3, 1)
        assert large > small


class TestLogLossMath:
    def test_log_loss_penalizes_confidence(self):
        confident_wrong = calculate_log_loss(0.01, 1)
        mild_wrong = calculate_log_loss(0.4, 1)
        assert confident_wrong > mild_wrong

    def test_log_loss_lower_better(self):
        good = calculate_log_loss(0.9, 1)
        bad = calculate_log_loss(0.6, 1)
        assert good < bad
