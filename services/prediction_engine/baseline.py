"""
Baseline Prediction Models (no numpy dependency)

Implements:
- Elo rating system
- Poisson goal model
- Dixon-Coles model
"""
import math
from typing import Dict, Optional, List
from dataclasses import dataclass
from datetime import datetime


@dataclass
class MatchResult:
    home_team: str
    away_team: str
    home_goals: int
    away_goals: int
    home_xg: Optional[float] = None
    away_xg: Optional[float] = None
    date: Optional[datetime] = None


@dataclass
class TeamForm:
    team_name: str
    elo: float = 1500.0
    home_elo: float = 1500.0
    away_elo: float = 1500.0
    goals_scored_recent: List[float] = None
    goals_conceded_recent: List[float] = None

    def __post_init__(self):
        self.goals_scored_recent = self.goals_scored_recent or []
        self.goals_conceded_recent = self.goals_conceded_recent or []


def _mean(vals: List[float]) -> float:
    return sum(vals) / len(vals) if vals else 0.0


class EloModel:
    """Elo rating system with home/away adjustment."""

    DEFAULT_K = 32
    HOME_ADVANTAGE = 100

    def __init__(self, k: float = DEFAULT_K):
        self.k = k
        self.teams: Dict[str, TeamForm] = {}

    def get_team(self, team_name: str) -> TeamForm:
        if team_name not in self.teams:
            self.teams[team_name] = TeamForm(team_name=team_name)
        return self.teams[team_name]

    def update_ratings(self, match: MatchResult):
        home = self.get_team(match.home_team)
        away = self.get_team(match.away_team)
        expected_home = self._expected_score(home.elo + self.HOME_ADVANTAGE, away.elo)
        if match.home_goals > match.away_goals:
            actual_home, actual_away = 1.0, 0.0
        elif match.home_goals < match.away_goals:
            actual_home, actual_away = 0.0, 1.0
        else:
            actual_home, actual_away = 0.5, 0.5
        home.elo += self.k * (actual_home - expected_home)
        away.elo += self.k * (actual_away - (1 - expected_home))
        home.goals_scored_recent.append(float(match.home_goals))
        home.goals_conceded_recent.append(float(match.away_goals))
        away.goals_scored_recent.append(float(match.away_goals))
        away.goals_conceded_recent.append(float(match.home_goals))
        if len(home.goals_scored_recent) > 10:
            home.goals_scored_recent.pop(0)
            home.goals_conceded_recent.pop(0)
        if len(away.goals_scored_recent) > 10:
            away.goals_scored_recent.pop(0)
            away.goals_conceded_recent.pop(0)

    def _expected_score(self, rating_a: float, rating_b: float) -> float:
        return 1.0 / (1.0 + 10.0 ** ((rating_b - rating_a) / 400.0))

    def predict(self, home_team: str, away_team: str) -> Dict[str, float]:
        home = self.get_team(home_team)
        away = self.get_team(away_team)
        home_adj = home.elo + self.HOME_ADVANTAGE
        e_home = self._expected_score(home_adj, away.elo)
        e_away = self._expected_score(away.elo, home_adj)
        e_draw = max(0.0, min(1.0, 1.0 - e_home - e_away + 0.5 * (e_home + e_away)))
        total = e_home + e_away + e_draw
        return {
            "home_win": round(e_home / total if total > 0 else e_home, 4),
            "draw": round(e_draw, 4),
            "away_win": round(e_away / total if total > 0 else e_away, 4),
            "home_elo": round(home.elo, 1),
            "away_elo": round(away.elo, 1),
        }

    def get_recent_form(self, team_name: str, n: int = 5) -> Dict[str, float]:
        team = self.get_team(team_name)
        scored = team.goals_scored_recent[-n:] if team.goals_scored_recent else [0.0] * n
        conceded = team.goals_conceded_recent[-n:] if team.goals_conceded_recent else [0.0] * n
        return {
            "avg_goals_scored": round(_mean(scored), 2),
            "avg_goals_conceded": round(_mean(conceded), 2),
            "form_points": len([g for g in scored if g > 0]),
        }


class PoissonModel:
    """Poisson goal scoring model (no numpy)."""

    def __init__(self, home_advantage: float = 0.25):
        self.home_advantage = home_advantage
        self.team_attack: Dict[str, List[float]] = {}
        self.team_defense: Dict[str, List[float]] = {}
        self.league_avg_goals = 2.5

    def fit(self, matches: List[MatchResult]):
        home_goals = [float(m.home_goals) for m in matches]
        away_goals = [float(m.away_goals) for m in matches]
        self.league_avg_goals = _mean(home_goals + away_goals) if (home_goals + away_goals) else 2.5
        for match in matches:
            for team in [match.home_team, match.away_team]:
                if team not in self.team_attack:
                    self.team_attack[team] = []
                    self.team_defense[team] = []
            self.team_attack[match.home_team].append(float(match.home_goals))
            self.team_defense[match.away_team].append(float(match.home_goals))
            self.team_attack[match.away_team].append(float(match.away_goals))
            self.team_defense[match.home_team].append(float(match.away_goals))
        fallback = [self.league_avg_goals / 2.0] * 5
        for team in self.team_attack:
            if len(self.team_attack.get(team, [])) < 3:
                self.team_attack[team] = list(fallback)
            if len(self.team_defense.get(team, [])) < 3:
                self.team_defense[team] = list(fallback)

    def _poisson_pmf(self, lam: float, k: int) -> float:
        if lam <= 0:
            return 1.0 if k == 0 else 0.0
        return math.exp(-lam) * (lam ** k) / math.factorial(k)

    def predict(self, home_team: str, away_team: str) -> Dict[str, any]:
        attack_home = _mean(self.team_attack.get(home_team, [self.league_avg_goals / 2.0]))
        defense_home = _mean(self.team_defense.get(home_team, [self.league_avg_goals / 2.0]))
        attack_away = _mean(self.team_attack.get(away_team, [self.league_avg_goals / 2.0]))
        defense_away = _mean(self.team_defense.get(away_team, [self.league_avg_goals / 2.0]))
        home_expected = (attack_home + defense_away) / 2.0 * (1.0 + self.home_advantage)
        away_expected = (attack_away + defense_home) / 2.0
        home_probs = {k: self._poisson_pmf(home_expected, k) for k in range(7)}
        away_probs = {k: self._poisson_pmf(away_expected, k) for k in range(7)}
        home_probs[6] += max(0.0, 1.0 - sum(home_probs.values()))
        away_probs[6] += max(0.0, 1.0 - sum(away_probs.values()))
        home_win = sum(home_probs[i] * away_probs[j] for i in range(1, 7) for j in range(0, i))
        away_win = sum(home_probs[i] * away_probs[j] for i in range(0, 7) for j in range(i + 1, 7))
        draw = sum(home_probs[i] * away_probs[j] for i in range(7) for j in range(7) if i == j)
        btts_yes = 1.0 - home_probs.get(0, 0) * away_probs.get(0, 0)
        over_25 = 1.0 - sum(home_probs[i] * away_probs[j] for i in range(3) for j in range(3))
        return {
            "home_win": round(home_win, 4),
            "draw": round(draw, 4),
            "away_win": round(away_win, 4),
            "btts_yes": round(btts_yes, 4),
            "over_25": round(over_25, 4),
            "home_expected_goals": round(home_expected, 2),
            "away_expected_goals": round(away_expected, 2),
        }


class DixonColesModel(PoissonModel):
    """Dixon-Coles model with 1-0 adjustment."""

    def __init__(self, rho: float = -0.15):
        super().__init__()
        self.rho = rho
        self.matches: List[MatchResult] = []

    def fit(self, matches: List[MatchResult]):
        self.matches = matches
        super().fit(matches)

    def predict(self, home_team: str, away_team: str) -> Dict[str, any]:
        base = super().predict(home_team, away_team)
        home_0 = self._poisson_pmf(base["home_expected_goals"], 1)
        away_0 = self._poisson_pmf(base["away_expected_goals"], 1)
        dc_adj = 1.0 + self.rho * home_0 * away_0
        return {
            **base,
            "home_win": round(base["home_win"] * dc_adj, 4),
            "draw": round(base["draw"] * dc_adj, 4),
            "away_win": round(base["away_win"] * dc_adj, 4),
        }
