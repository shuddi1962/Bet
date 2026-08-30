"""
Feature Engineering Module (no pandas/numpy)

Builds rolling and time-aware features for predictions.
"""
from typing import List, Dict, Optional
from dataclasses import dataclass
from datetime import datetime, timedelta


@dataclass
class TeamMatchRecord:
    team: str
    opponent: str
    is_home: bool
    goals_scored: int
    goals_conceded: int
    shots: Optional[int] = None
    shots_on_target: Optional[int] = None
    corners: Optional[int] = None
    cards: Optional[int] = None
    fouls: Optional[int] = None
    xg: Optional[float] = None
    xga: Optional[float] = None
    date: Optional[datetime] = None
    result: Optional[str] = None  # 'W', 'D', 'L'


def _mean(vals: List[float]) -> float:
    return sum(vals) / len(vals) if vals else 0.0


def calculate_form_points(matches: List[TeamMatchRecord], n: int = 5) -> float:
    if not matches:
        return 0.0
    points = {'W': 3, 'D': 1, 'L': 0}
    recent = matches[-n:]
    return sum(points.get(m.result, 0) for m in recent) / (3 * n)


def rolling_average(matches: List[TeamMatchRecord], metric: str, n: int = 5) -> Optional[float]:
    if not matches:
        return None
    values = [getattr(m, metric, None) for m in matches[-n:]]
    valid = [v for v in values if v is not None]
    if not valid:
        return None
    return round(_mean([float(v) for v in valid]), 2)


def calculate_goals_avg(matches: List[TeamMatchRecord], n: int = 5) -> Dict[str, Optional[float]]:
    if not matches:
        return {"scored": None, "conceded": None}
    recent = matches[-n:]
    scored = [m.goals_scored for m in recent if m.goals_scored is not None]
    conceded = [m.goals_conceded for m in recent if m.goals_conceded is not None]
    return {
        "scored": round(_mean([float(x) for x in scored]), 2) if scored else None,
        "conceded": round(_mean([float(x) for x in conceded]), 2) if conceded else None,
    }


def calculate_btts_rate(matches: List[TeamMatchRecord], n: int = 10) -> Optional[float]:
    if not matches:
        return None
    recent = matches[-n:]
    btts = sum(1 for m in recent if m.goals_scored is not None and m.goals_conceded is not None
               and m.goals_scored > 0 and m.goals_conceded > 0)
    return round(btts / len(recent), 3) if recent else None


def calculate_over_rate(matches: List[TeamMatchRecord], threshold: float = 2.5, n: int = 10) -> Optional[float]:
    if not matches:
        return None
    recent = matches[-n:]
    over = sum(1 for m in recent if m.goals_scored is not None and m.goals_conceded is not None
               and (m.goals_scored + m.goals_conceded) > threshold)
    return round(over / len(recent), 3) if recent else None


def calculate_clean_sheet_rate(matches: List[TeamMatchRecord], n: int = 10) -> Optional[float]:
    if not matches:
        return None
    recent = matches[-n:]
    cs = sum(1 for m in recent if m.goals_conceded == 0)
    return round(cs / len(recent), 3) if recent else None


def calculate_failed_to_score_rate(matches: List[TeamMatchRecord], n: int = 10) -> Optional[float]:
    if not matches:
        return None
    recent = matches[-n:]
    fts = sum(1 for m in recent if m.goals_scored == 0)
    return round(fts / len(recent), 3) if recent else None


def calculate_rest_days(last_match_date: Optional[datetime], fixture_date: datetime) -> Optional[int]:
    if last_match_date is None:
        return None
    return (fixture_date - last_match_date).days


class FeatureBuilder:
    """Build features for a team from match history."""

    def __init__(self, n_recent: int = 5):
        self.n_recent = n_recent

    def build_team_features(self, team_matches: List[TeamMatchRecord], fixture_date: datetime) -> Dict[str, any]:
        if not team_matches:
            return {"data_quality": "insufficient"}
        pre_match = [m for m in team_matches if m.date and m.date < fixture_date]
        if not pre_match:
            return {"data_quality": "insufficient"}
        n = self.n_recent
        goals = calculate_goals_avg(pre_match, n)
        form = calculate_form_points(pre_match, n)
        last_match = max((m for m in pre_match if m.date), key=lambda x: x.date, default=None)
        rest = calculate_rest_days(last_match.date if last_match else None, fixture_date)
        return {
            "form_points": form,
            "goals_scored_avg": goals["scored"],
            "goals_conceded_avg": goals["conceded"],
            "shots_avg": rolling_average(pre_match, "shots", n),
            "shots_on_target_avg": rolling_average(pre_match, "shots_on_target", n),
            "corners_avg": rolling_average(pre_match, "corners", n),
            "cards_avg": rolling_average(pre_match, "cards", n),
            "fouls_avg": rolling_average(pre_match, "fouls", n),
            "xg_avg": rolling_average(pre_match, "xg", n),
            "xga_avg": rolling_average(pre_match, "xga", n),
            "btts_rate": calculate_btts_rate(pre_match, 10),
            "over_25_rate": calculate_over_rate(pre_match, 2.5, 10),
            "over_15_rate": calculate_over_rate(pre_match, 1.5, 10),
            "clean_sheet_rate": calculate_clean_sheet_rate(pre_match, 10),
            "failed_to_score_rate": calculate_failed_to_score_rate(pre_match, 10),
            "rest_days": rest,
            "sample_size": len(pre_match),
            "data_quality": self._determine_quality(len(pre_match)),
        }

    def _determine_quality(self, sample_size: int) -> str:
        if sample_size >= 15:
            return "a"
        elif sample_size >= 10:
            return "b"
        elif sample_size >= 5:
            return "c"
        elif sample_size >= 1:
            return "d"
        return "insufficient"


def build_match_features(home_team_matches: List[TeamMatchRecord], away_team_matches: List[TeamMatchRecord],
                         home_elo: float, away_elo: float, fixture_date: datetime) -> Dict[str, any]:
    builder = FeatureBuilder()
    home_features = builder.build_team_features(home_team_matches, fixture_date)
    away_features = builder.build_team_features(away_team_matches, fixture_date)
    elo_diff = home_elo - away_elo
    return {
        "home": home_features,
        "away": away_features,
        "derived": {
            "elo_difference": round(elo_diff, 1),
            "elo_ratio": round((home_elo + 100) / (away_elo + 100), 3),
            "home_advantage": 1.0,
            "form_difference": round((home_features.get("form_points", 0) or 0) - (away_features.get("form_points", 0) or 0), 3),
            "goals_scored_diff": round((home_features.get("goals_scored_avg", 0) or 0) - (away_features.get("goals_scored_avg", 0) or 0), 2),
            "goals_conceded_diff": round((away_features.get("goals_conceded_avg", 0) or 0) - (home_features.get("goals_conceded_avg", 0) or 0), 2),
        }
    }
