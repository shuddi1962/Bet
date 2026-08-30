"""
Unit tests for baseline prediction models
"""
import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent / "services" / "prediction_engine"))

from baseline import EloModel, PoissonModel, DixonColesModel, MatchResult


def make_match(home, away, h, a, date=None):
    return MatchResult(
        home_team=home,
        away_team=away,
        home_goals=h,
        away_goals=a,
        date=date
    )


class TestEloModel:
    def test_initial_rating(self):
        elo = EloModel()
        assert elo.get_team("Arsenal").elo == 1500.0

    def test_home_win_increases_home_elo(self):
        elo = EloModel()
        initial_home = elo.get_team("Arsenal").elo
        initial_away = elo.get_team("Chelsea").elo

        match = make_match("Arsenal", "Chelsea", 2, 0)
        elo.update_ratings(match)

        assert elo.get_team("Arsenal").elo > initial_home
        assert elo.get_team("Chelsea").elo < initial_away

    def test_away_win_increases_away_elo(self):
        elo = EloModel()
        match = make_match("Arsenal", "Chelsea", 0, 2)
        elo.update_ratings(match)

        assert elo.get_team("Chelsea").elo > 1500.0
        assert elo.get_team("Arsenal").elo < 1500.0

    def test_draw_balances_elo(self):
        elo = EloModel()
        initial = elo.get_team("Arsenal").elo
        match = make_match("Arsenal", "Chelsea", 1, 1)
        elo.update_ratings(match)

        assert elo.get_team("Arsenal").elo == pytest.approx(initial, 0.01)

    def test_predict_returns_valid_probabilities(self):
        elo = EloModel()
        elo.update_ratings(make_match("Arsenal", "Chelsea", 3, 0))

        pred = elo.predict("Arsenal", "Chelsea")

        assert 0 <= pred["home_win"] <= 1
        assert 0 <= pred["draw"] <= 1
        assert 0 <= pred["away_win"] <= 1
        assert abs(pred["home_win"] + pred["draw"] + pred["away_win"] - 1.0) < 0.05

    def test_form_tracking(self):
        elo = EloModel()
        elo.update_ratings(make_match("Arsenal", "Chelsea", 2, 1))
        elo.update_ratings(make_match("Arsenal", "Liverpool", 3, 0))
        elo.update_ratings(make_match("Arsenal", "Man Utd", 1, 1))

        form = elo.get_recent_form("Arsenal", n=5)
        assert "avg_goals_scored" in form
        assert "avg_goals_conceded" in form


class TestPoissonModel:
    def test_fit_and_predict(self):
        matches = [
            make_match("A", "B", 2, 1),
            make_match("B", "A", 1, 1),
            make_match("A", "C", 3, 0),
            make_match("C", "A", 0, 2),
        ]
        model = PoissonModel()
        model.fit(matches)

        pred = model.predict("A", "B")

        assert "home_win" in pred
        assert "draw" in pred
        assert "away_win" in pred
        assert 0 <= pred["home_win"] <= 1
        assert 0 <= pred["draw"] <= 1
        assert 0 <= pred["away_win"] <= 1

    def test_1x2_sums_to_one(self):
        matches = [make_match("A", "B", i % 4, (i + 1) % 4) for i in range(20)]
        model = PoissonModel()
        model.fit(matches)

        pred = model.predict("A", "B")
        total = pred["home_win"] + pred["draw"] + pred["away_win"]
        assert abs(total - 1.0) < 0.05

    def test_btts_calculation(self):
        matches = [make_match("A", "B", 2, 1) for _ in range(10)]
        model = PoissonModel()
        model.fit(matches)

        pred = model.predict("A", "B")
        assert 0 <= pred["btts_yes"] <= 1


class TestDixonColesModel:
    def test_inherits_poisson(self):
        model = DixonColesModel()
        assert isinstance(model, PoissonModel)

    def test_predict_includes_adjustment(self):
        matches = [make_match("A", "B", 1, 1) for _ in range(5)]
        model = DixonColesModel()
        model.fit(matches)

        pred = model.predict("A", "B")
        assert "home_win" in pred
        assert "draw" in pred
        assert "away_win" in pred
