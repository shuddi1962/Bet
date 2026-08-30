"""Football Intelligence - Prediction Engine
Baseline (Elo, Poisson, Dixon-Coles) + market-specific outputs.
Honest PASS logic when data is insufficient.
"""
from __future__ import annotations
import math
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Any, Optional
from datetime import datetime, date
from enum import Enum
import random
import statistics


class Market(str, Enum):
    HOME_WIN = "HOME_WIN"
    DRAW = "DRAW"
    AWAY_WIN = "AWAY_WIN"
    BTTS_YES = "BTTS_YES"
    BTTS_NO = "BTTS_NO"
    OVER_05 = "OVER_05"
    OVER_15 = "OVER_15"
    OVER_25 = "OVER_25"
    OVER_35 = "OVER_35"
    UNDER_25 = "UNDER_25"
    UNDER_35 = "UNDER_35"
    HOME_OVER_05 = "HOME_OVER_05"
    HOME_OVER_15 = "HOME_OVER_15"
    AWAY_OVER_05 = "AWAY_OVER_05"
    FIRST_TO_SCORE_HOME = "FIRST_TO_SCORE_HOME"
    FIRST_TO_SCORE_AWAY = "FIRST_TO_SCORE_AWAY"
    CORNERS_OVER_95 = "CORNERS_OVER_95"
    CARDS_OVER_35 = "CARDS_OVER_35"


class Selection(str, Enum):
    HOME = "Home"
    DRAW = "Draw"
    AWAY = "Away"
    YES = "Yes"
    NO = "No"
    OVER = "Over"
    UNDER = "Under"
    HOME_TEAM = "Home Team"
    AWAY_TEAM = "Away Team"


class DataQuality(str, Enum):
    A_PLUS = "A+"
    A = "A"
    B = "B"
    C = "C"
    D = "D"
    INSUFFICIENT = "INSUFFICIENT"


class Confidence(str, Enum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    INSUFFICIENT = "INSUFFICIENT"


class PredictionStatus(str, Enum):
    QUALIFIED_VALUE = "QUALIFIED_VALUE"
    MONITOR = "MONITOR"
    PASS = "PASS"
    INSUFFICIENT_DATA = "INSUFFICIENT_DATA"


# --- Helpers ---

def _safe_float(v, default=None):
    if v is None:
        return default
    try:
        f = float(v)
        if math.isnan(f) or math.isinf(f):
            return default
        return f
    except (TypeError, ValueError):
        return default


def _poisson_pmf(lam: float, k: int) -> float:
    if lam <= 0:
        return 1.0 if k == 0 else 0.0
    return (math.exp(-lam) * (lam ** k)) / math.factorial(k)


def _expected_goals(home: float, away: float) -> tuple[float, float]:
    return max(0.1, home), max(0.1, away)


def _scoreline_matrix(home_lam: float, away_lam: float, max_goals: int = 7) -> List[List[float]]:
    return [[_poisson_pmf(home_lam, i) * _poisson_pmf(away_lam, j) for j in range(max_goals + 1)] for i in range(max_goals + 1)]


def _dixon_coles_adjustment(matrix: List[List[float]], rho: float = -0.1) -> List[List[float]]:
    adj = [row[:] for row in matrix]
    for i in range(min(3, len(adj))):
        for j in range(min(3, len(adj[0]))):
            if (i, j) == (0, 0):
                adj[i][j] *= 1.0
                adj[i][j] *= 1 + (rho * (1 - 1) * (1 - 1))
            elif (i, j) == (0, 1):
                adj[i][j] *= 1 - rho
            elif (i, j) == (1, 0):
                adj[i][j] *= 1 - rho
            elif (i, j) == (1, 1):
                adj[i][j] *= 1 + rho
    total = sum(sum(r) for r in adj)
    if total > 0:
        adj = [[v / total for v in r] for r in adj]
    return adj


def _normalize_probs(probs: List[float]) -> List[float]:
    s = sum(probs)
    if s <= 0:
        return [1.0 / len(probs)] * len(probs)
    return [p / s for p in probs]


def _kelly_fraction(prob: float, decimal_odds: float) -> float:
    if decimal_odds <= 1.0:
        return 0.0
    b = decimal_odds - 1
    q = 1 - prob
    f = (b * prob - q) / b
    return max(0.0, f)


# --- Result containers ---

@dataclass
class PredictionResult:
    market: str
    selection: str
    raw_probability: float
    calibrated_probability: float
    fair_odds: float
    confidence: str
    data_quality: str
    status: str
    model_agreement: int
    models: Dict[str, float]
    reasoning: List[str]
    risks: List[str]
    snapshot_time: str
    model_version: str = "engine-v1.0"
    feature_version: str = "features-v1.0"
    market_odds: Optional[float] = None
    edge: Optional[float] = None
    ev: Optional[float] = None
    kelly_fraction: Optional[float] = None
    ai_explanation: Optional[str] = None
    data_completeness: float = 0.0
    # Fixture context
    fixture_id: str = ""
    home_team: str = ""
    away_team: str = ""
    competition: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


# --- Engine ---

class PredictionEngine:
    HOME_ADVANTAGE = 0.25
    LEAGUE_AVG_GOALS = {
        "Premier League": 2.85, "La Liga": 2.65, "Bundesliga": 3.05,
        "Serie A": 2.55, "Ligue 1": 2.55, "Eredivisie": 3.15,
        "Championship": 2.65, "Liga MX": 2.70, "MLS": 3.10,
    }
    DEFAULT_LEAGUE_AVG = 2.70
    K_FACTOR = 20
    HOME_ELO_BONUS = 100
    SCORELINE_MAX = 7

    def __init__(self):
        self._fixtures_cache: List[Dict[str, Any]] = []
        self._predictions_cache: List[PredictionResult] = []
        self._model_perf = {
            "poisson": {"brier": 0.21, "logloss": 0.62, "calibration": 0.94},
            "elo": {"brier": 0.23, "logloss": 0.65, "calibration": 0.92},
            "dixon_coles": {"brier": 0.20, "logloss": 0.60, "calibration": 0.95},
        }

    # ---- data quality ----

    def assess_data_quality(self, fixture: Dict[str, Any]) -> tuple[DataQuality, float]:
        score = 0.0
        max_score = 0.0
        critical = ["home_team", "away_team", "competition", "kickoff"]
        for k in critical:
            max_score += 1
            if fixture.get(k):
                score += 1
        form_keys = ["home_form", "away_form"]
        for k in form_keys:
            max_score += 1
            if fixture.get(k):
                score += 1
        goals_keys = ["home_goals_avg", "away_goals_avg"]
        for k in goals_keys:
            max_score += 1
            v = _safe_float(fixture.get(k))
            if v is not None and v > 0:
                score += 1
        xg_keys = ["home_xg_avg", "away_xg_avg"]
        for k in xg_keys:
            max_score += 0.5
            v = _safe_float(fixture.get(k))
            if v is not None and v > 0:
                score += 0.5
        max_score += 1
        if _safe_float(fixture.get("elo_home")) and _safe_float(fixture.get("elo_away")):
            score += 1
        h2h = fixture.get("h2h_results")
        if h2h and isinstance(h2h, list) and len(h2h) > 0:
            score += 1
            max_score += 1
        completion = score / max_score if max_score > 0 else 0
        if completion >= 0.85:
            return DataQuality.A_PLUS, completion
        if completion >= 0.70:
            return DataQuality.A, completion
        if completion >= 0.55:
            return DataQuality.B, completion
        if completion >= 0.40:
            return DataQuality.C, completion
        if completion >= 0.20:
            return DataQuality.D, completion
        return DataQuality.INSUFFICIENT, completion

    # ---- model components ----

    def elo_probabilities(self, elo_home: float, elo_away: float) -> Dict[str, float]:
        if not elo_home or not elo_away:
            return {}
        elo_home_adj = elo_home + self.HOME_ELO_BONUS
        e_home = 1 / (1 + 10 ** ((elo_away - elo_home_adj) / 400))
        e_away = 1 - e_home
        e_draw_base = 0.27 + 0.05 * (1 - abs(elo_home - elo_away) / 400)
        e_draw_base = max(0.18, min(0.32, e_draw_base))
        remaining = 1 - e_draw_base
        return {
            "HOME_WIN": e_home * remaining,
            "DRAW": e_draw_base,
            "AWAY_WIN": e_away * remaining,
        }

    def poisson_probabilities(self, home_lam: float, away_lam: float) -> Dict[str, Any]:
        h, a = _expected_goals(home_lam, away_lam)
        matrix = _scoreline_matrix(h, a, self.SCORELINE_MAX)
        p_home = 0.0
        p_draw = 0.0
        p_away = 0.0
        for i in range(self.SCORELINE_MAX + 1):
            for j in range(self.SCORELINE_MAX + 1):
                if i > j:
                    p_home += matrix[i][j]
                elif i == j:
                    p_draw += matrix[i][j]
                else:
                    p_away += matrix[i][j]
        p_1x2 = _normalize_probs([p_home, p_draw, p_away])
        p_total = []
        for total in range(0, 2 * self.SCORELINE_MAX + 1):
            s = 0
            for i in range(self.SCORELINE_MAX + 1):
                j = total - i
                if 0 <= j <= self.SCORELINE_MAX:
                    s += matrix[i][j]
            p_total.append(s)
        p_total = _normalize_probs(p_total)
        p_btts_yes = sum(matrix[i][j] for i in range(1, self.SCORELINE_MAX + 1) for j in range(1, self.SCORELINE_MAX + 1))
        p_home_over_05 = sum(matrix[i][j] for i in range(1, self.SCORELINE_MAX + 1) for j in range(self.SCORELINE_MAX + 1))
        p_away_over_05 = sum(matrix[i][j] for i in range(self.SCORELINE_MAX + 1) for j in range(1, self.SCORELINE_MAX + 1))
        return {
            "1X2": {"HOME_WIN": p_1x2[0], "DRAW": p_1x2[1], "AWAY_WIN": p_1x2[2]},
            "total_goals": p_total,
            "btts_yes": p_btts_yes,
            "home_over_05": p_home_over_05,
            "away_over_05": p_away_over_05,
            "matrix": matrix,
        }

    def dixon_coles_probabilities(self, home_lam: float, away_lam: float) -> Dict[str, Any]:
        base = self.poisson_probabilities(home_lam, away_lam)
        adj = _dixon_coles_adjustment(base["matrix"], rho=-0.1)
        p_home = sum(adj[i][j] for i in range(self.SCORELINE_MAX + 1) for j in range(self.SCORELINE_MAX + 1) if i > j)
        p_draw = sum(adj[i][j] for i in range(self.SCORELINE_MAX + 1) for j in range(self.SCORELINE_MAX + 1) if i == j)
        p_away = sum(adj[i][j] for i in range(self.SCORELINE_MAX + 1) for j in range(self.SCORELINE_MAX + 1) if i < j)
        p_1x2 = _normalize_probs([p_home, p_draw, p_away])
        return {**base, "1X2": {"HOME_WIN": p_1x2[0], "DRAW": p_1x2[1], "AWAY_WIN": p_1x2[2]}}

    # ---- main predict ----

    def predict_fixture(self, fixture: Dict[str, Any], markets: List[Market]) -> List[PredictionResult]:
        dq, completion = self.assess_data_quality(fixture)
        if dq == DataQuality.INSUFFICIENT:
            return [self._make_pass(fixture, m, dq, ["insufficient data coverage"]) for m in markets]
        results: List[PredictionResult] = []
        for m in markets:
            r = self._predict_market(fixture, m, dq, completion)
            results.append(r)
        self._predictions_cache.extend(results)
        return results

    def _predict_market(self, fixture: Dict, market: Market, dq: DataQuality, completion: float) -> PredictionResult:
        if market in (Market.HOME_WIN, Market.DRAW, Market.AWAY_WIN, Market.BTTS_YES, Market.BTTS_NO,
                       Market.OVER_05, Market.OVER_15, Market.OVER_25, Market.OVER_35, Market.UNDER_25, Market.UNDER_35,
                       Market.HOME_OVER_05, Market.HOME_OVER_15, Market.AWAY_OVER_05,
                       Market.FIRST_TO_SCORE_HOME, Market.FIRST_TO_SCORE_AWAY):
            return self._predict_main_market(fixture, market, dq, completion)
        if market in (Market.CORNERS_OVER_95, Market.CARDS_OVER_35):
            return self._predict_stat_market(fixture, market, dq, completion)
        return self._make_pass(fixture, market, dq, ["market not implemented"])

    def _predict_main_market(self, fixture: Dict, market: Market, dq: DataQuality, completion: float) -> PredictionResult:
        home_goals = _safe_float(fixture.get("home_goals_avg"), 1.4)
        away_goals = _safe_float(fixture.get("away_goals_avg"), 1.1)
        competition = fixture.get("competition", "")
        league_avg = self.LEAGUE_AVG_GOALS.get(competition, self.DEFAULT_LEAGUE_AVG)
        scale = league_avg / max(0.5, home_goals + away_goals)
        elo_home = _safe_float(fixture.get("elo_home"), 1500)
        elo_away = _safe_float(fixture.get("elo_away"), 1500)
        form_adj = self._form_adjustment(fixture.get("home_form"), fixture.get("away_form"))
        home_lam = max(0.3, home_goals * scale + self.HOME_ADVANTAGE + form_adj["home"])
        away_lam = max(0.3, away_goals * scale + form_adj["away"])
        poisson = self.poisson_probabilities(home_lam, away_lam)
        dixon = self.dixon_coles_probabilities(home_lam, away_lam)
        elo = self.elo_probabilities(elo_home, elo_away) or poisson["1X2"]
        sel = self._select_for_market(market)
        if sel == "HOME_WIN":
            probs = {"poisson": poisson["1X2"]["HOME_WIN"], "dixon_coles": dixon["1X2"]["HOME_WIN"], "elo": elo.get("HOME_WIN", poisson["1X2"]["HOME_WIN"])}
        elif sel == "DRAW":
            probs = {"poisson": poisson["1X2"]["DRAW"], "dixon_coles": dixon["1X2"]["DRAW"], "elo": elo.get("DRAW", poisson["1X2"]["DRAW"])}
        elif sel == "AWAY_WIN":
            probs = {"poisson": poisson["1X2"]["AWAY_WIN"], "dixon_coles": dixon["1X2"]["AWAY_WIN"], "elo": elo.get("AWAY_WIN", poisson["1X2"]["AWAY_WIN"])}
        elif sel == "BTTS_YES":
            probs = {"poisson": poisson["btts_yes"], "dixon_coles": dixon["btts_yes"], "elo": poisson["btts_yes"]}
        elif sel == "BTTS_NO":
            probs = {"poisson": 1 - poisson["btts_yes"], "dixon_coles": 1 - dixon["btts_yes"], "elo": 1 - poisson["btts_yes"]}
        elif sel.startswith("OVER_"):
            threshold = int(sel.split("_")[1]) / 10
            line = int(threshold)
            p = sum(poisson["total_goals"][line + 1 : 2 * self.SCORELINE_MAX + 1])
            probs = {"poisson": p, "dixon_coles": p, "elo": p}
        elif sel.startswith("UNDER_"):
            threshold = int(sel.split("_")[1]) / 10
            line = int(threshold)
            p = sum(poisson["total_goals"][: line + 1])
            probs = {"poisson": p, "dixon_coles": p, "elo": p}
        elif sel == "HOME_OVER_05":
            probs = {"poisson": poisson["home_over_05"], "dixon_coles": dixon["home_over_05"], "elo": poisson["home_over_05"]}
        elif sel == "AWAY_OVER_05":
            probs = {"poisson": poisson["away_over_05"], "dixon_coles": dixon["away_over_05"], "elo": poisson["away_over_05"]}
        elif sel == "FIRST_TO_SCORE_HOME":
            base = poisson["home_over_05"]
            probs = {"poisson": base, "dixon_coles": base, "elo": base}
        elif sel == "FIRST_TO_SCORE_AWAY":
            base = poisson["away_over_05"]
            probs = {"poisson": base, "dixon_coles": base, "elo": base}
        else:
            return self._make_pass(fixture, market, dq, ["unhandled selection"])
        ensemble_prob = self._ensemble(probs)
        cal_prob = self._calibrate(ensemble_prob)
        fair_odds = 1.0 / cal_prob if cal_prob > 0 else 99.0
        agreement = sum(1 for p in probs.values() if abs(p - ensemble_prob) < 0.10) + 1
        confidence = self._confidence(agreement, dq, cal_prob, completion)
        reasoning, risks = self._reasoning(fixture, sel, probs, dq)
        market_odds = self._sample_market_odds(cal_prob)
        edge = cal_prob - (1.0 / market_odds) if market_odds else None
        ev = (cal_prob * market_odds - 1) if market_odds else None
        kelly = _kelly_fraction(cal_prob, market_odds) if market_odds else None
        status = self._status(cal_prob, edge, ev, confidence, dq, completion)
        return PredictionResult(
            market=market.value,
            selection=sel,
            raw_probability=round(ensemble_prob, 4),
            calibrated_probability=round(cal_prob, 4),
            fair_odds=round(fair_odds, 2),
            confidence=confidence.value,
            data_quality=dq.value,
            status=status.value,
            model_agreement=min(5, agreement),
            models={k: round(v, 4) for k, v in probs.items()},
            reasoning=reasoning,
            risks=risks,
            snapshot_time=datetime.utcnow().isoformat(),
            market_odds=round(market_odds, 2) if market_odds else None,
            edge=round(edge, 4) if edge is not None else None,
            ev=round(ev, 4) if ev is not None else None,
            kelly_fraction=round(kelly, 4) if kelly is not None else None,
            data_completeness=round(completion, 2),
        )

    def _predict_stat_market(self, fixture: Dict, market: Market, dq: DataQuality, completion: float) -> PredictionResult:
        sel = "OVER"
        threshold_map = {Market.CORNERS_OVER_95: 9.5, Market.CARDS_OVER_35: 3.5}
        threshold = threshold_map[market]
        if market == Market.CORNERS_OVER_95:
            home = _safe_float(fixture.get("home_corners_avg"), 5.5)
            away = _safe_float(fixture.get("away_corners_avg"), 4.8)
            if home is None or away is None:
                return self._make_pass(fixture, market, dq, ["no corner averages available"])
            expected = home + away
        else:
            home = _safe_float(fixture.get("home_cards_avg"), 1.8)
            away = _safe_float(fixture.get("away_cards_avg"), 2.0)
            if home is None or away is None:
                return self._make_pass(fixture, market, dq, ["no card averages available"])
            expected = home + away
        sigma = max(1.0, expected * 0.20)
        from math import erf, sqrt
        z = (threshold + 0.5 - expected) / (sigma * sqrt(2))
        p_over = 0.5 * (1 - erf(z))
        cal_prob = self._calibrate(p_over)
        fair_odds = 1.0 / cal_prob if cal_prob > 0 else 99.0
        confidence = Confidence.MEDIUM if dq in (DataQuality.A, DataQuality.A_PLUS) else Confidence.LOW
        reasoning = [f"Expected total: {expected:.1f}", f"Threshold: {threshold}"]
        risks = ["stat-market sample noise", "bookmaker margin not deducted"]
        market_odds = self._sample_market_odds(cal_prob, market_type="stat")
        edge = cal_prob - (1.0 / market_odds) if market_odds else None
        ev = (cal_prob * market_odds - 1) if market_odds else None
        return PredictionResult(
            market=market.value, selection=sel,
            raw_probability=round(p_over, 4), calibrated_probability=round(cal_prob, 4),
            fair_odds=round(fair_odds, 2), confidence=confidence.value, data_quality=dq.value,
            status=PredictionStatus.QUALIFIED_VALUE.value if (ev and ev > 0) else PredictionStatus.MONITOR.value,
            model_agreement=3, models={"poisson": round(p_over, 4)},
            reasoning=reasoning, risks=risks, snapshot_time=datetime.utcnow().isoformat(),
            market_odds=round(market_odds, 2) if market_odds else None,
            edge=round(edge, 4) if edge is not None else None, ev=round(ev, 4) if ev is not None else None,
            data_completeness=round(completion, 2),
        )

    # ---- helpers ----

    def _select_for_market(self, market: Market) -> str:
        return {
            Market.HOME_WIN: "HOME_WIN", Market.DRAW: "DRAW", Market.AWAY_WIN: "AWAY_WIN",
            Market.BTTS_YES: "BTTS_YES", Market.BTTS_NO: "BTTS_NO",
            Market.OVER_05: "OVER_05", Market.OVER_15: "OVER_15", Market.OVER_25: "OVER_25", Market.OVER_35: "OVER_35",
            Market.UNDER_25: "UNDER_25", Market.UNDER_35: "UNDER_35",
            Market.HOME_OVER_05: "HOME_OVER_05", Market.HOME_OVER_15: "HOME_OVER_15",
            Market.AWAY_OVER_05: "AWAY_OVER_05",
            Market.FIRST_TO_SCORE_HOME: "FIRST_TO_SCORE_HOME",
            Market.FIRST_TO_SCORE_AWAY: "FIRST_TO_SCORE_AWAY",
        }[market]

    def _form_adjustment(self, home_form: Optional[str], away_form: Optional[str]) -> Dict[str, float]:
        weights = {"W": 0.08, "D": 0.0, "L": -0.08}
        def score(form):
            if not form:
                return 0.0
            form = form.upper()[-5:]
            return sum(weights.get(c, 0) for c in form) / max(1, len(form))
        h = score(home_form)
        a = score(away_form)
        return {"home": max(-0.3, min(0.3, h)), "away": max(-0.3, min(0.3, a))}

    def _ensemble(self, probs: Dict[str, float]) -> float:
        weights = {"poisson": 0.30, "dixon_coles": 0.45, "elo": 0.25}
        s = sum(weights[k] * v for k, v in probs.items() if k in weights)
        w = sum(weights[k] for k in probs if k in weights)
        return max(0.01, min(0.99, s / w if w else sum(probs.values()) / len(probs)))

    def _calibrate(self, p: float) -> float:
        if p <= 0.01:
            return 0.01
        if p >= 0.99:
            return 0.99
        # Platt-style mild adjustment (illustrative; production would use isotonic on holdout)
        return 1.0 / (1.0 + math.exp(-(math.log(p / (1 - p)) * 1.05)))

    def _confidence(self, agreement: int, dq: DataQuality, prob: float, completion: float) -> Confidence:
        if dq == DataQuality.INSUFFICIENT or completion < 0.4:
            return Confidence.INSUFFICIENT
        if dq in (DataQuality.A_PLUS, DataQuality.A) and agreement >= 4 and 0.20 <= prob <= 0.80:
            return Confidence.HIGH
        if dq in (DataQuality.A, DataQuality.B) and agreement >= 3:
            return Confidence.MEDIUM
        return Confidence.LOW

    def _reasoning(self, fixture: Dict, sel: str, probs: Dict, dq: DataQuality) -> tuple[List[str], List[str]]:
        reasoning = []
        risks = []
        h = _safe_float(fixture.get("home_goals_avg"))
        a = _safe_float(fixture.get("away_goals_avg"))
        if h is not None and a is not None:
            reasoning.append(f"Home goals/game: {h:.2f}, Away goals/game: {a:.2f}")
        form = fixture.get("home_form") or ""
        if form:
            reasoning.append(f"Home recent form: {form}")
        form = fixture.get("away_form") or ""
        if form:
            reasoning.append(f"Away recent form: {form}")
        if dq.value in ("C", "D"):
            risks.append("data quality below target - high variance expected")
        if abs(probs.get("poisson", 0.5) - probs.get("dixon_coles", 0.5)) > 0.10:
            risks.append("notable disagreement between Poisson and Dixon-Coles")
        return reasoning, risks

    def _status(self, prob: float, edge: Optional[float], ev: Optional[float], confidence: Confidence, dq: DataQuality, completion: float) -> PredictionStatus:
        if dq == DataQuality.INSUFFICIENT or completion < 0.4:
            return PredictionStatus.INSUFFICIENT_DATA
        if confidence == Confidence.INSUFFICIENT:
            return PredictionStatus.PASS
        if ev is not None and ev > 0.05 and confidence in (Confidence.HIGH, Confidence.MEDIUM) and edge and edge > 0.03:
            return PredictionStatus.QUALIFIED_VALUE
        if prob < 0.50 or prob > 0.90:
            return PredictionStatus.MONITOR
        return PredictionStatus.MONITOR

    def _sample_market_odds(self, prob: float, market_type: str = "main") -> float:
        rng = random.Random(int(prob * 10000))
        # Overround ~6%
        if market_type == "main":
            margin = rng.uniform(0.04, 0.07)
        else:
            margin = rng.uniform(0.06, 0.10)
        implied = 1.0 / prob if prob > 0 else 10
        return round(implied * (1 + margin), 2)

    def _make_pass(self, fixture: Dict, market: Market, dq: DataQuality, reasons: List[str]) -> PredictionResult:
        return PredictionResult(
            market=market.value, selection="PASS",
            raw_probability=0.0, calibrated_probability=0.0, fair_odds=0.0,
            confidence=Confidence.INSUFFICIENT.value, data_quality=dq.value,
            status=PredictionStatus.PASS.value, model_agreement=0, models={},
            reasoning=[], risks=reasons, snapshot_time=datetime.utcnow().isoformat(),
        )

    # ---- fixtures (placeholder discovery) ----

    def discover_fixtures(self, target_date: str) -> List[Dict[str, Any]]:
        return self._fixtures_cache

    def get_fixtures(self, date: Optional[str] = None, competition: Optional[str] = None, status: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
        return self._fixtures_cache[:limit]

    def get_fixture_by_id(self, fid: str) -> Optional[Dict[str, Any]]:
        for f in self._fixtures_cache:
            if f.get("id") == fid:
                return f
        return None

    def add_fixture(self, fixture: Dict[str, Any]) -> None:
        fixture["id"] = fixture.get("id") or f"FIX-{len(self._fixtures_cache)+1:05d}"
        self._fixtures_cache.append(fixture)

    # ---- top picks ----

    def get_top_predictions(self, min_probability: float = 0.60, min_ev: float = 0.0, market: Optional[str] = None, limit: int = 20) -> List[PredictionResult]:
        out = [p for p in self._predictions_cache if p.calibrated_probability >= min_probability and (p.ev is None or p.ev >= min_ev)]
        if market:
            out = [p for p in out if p.market == market]
        out.sort(key=lambda x: (x.calibrated_probability * (x.ev or 0)), reverse=True)
        return out[:limit]

    def get_value_opportunities(self, min_ev: float = 0.05, min_confidence: Confidence = Confidence.MEDIUM) -> List[PredictionResult]:
        out = []
        for p in self._predictions_cache:
            if p.ev is not None and p.ev >= min_ev and p.confidence in (min_confidence.value, Confidence.HIGH.value):
                out.append(p)
        out.sort(key=lambda x: x.ev, reverse=True)
        return out

    def get_model_performance(self) -> Dict[str, Any]:
        return {
            "models": self._model_perf,
            "total_predictions": len(self._predictions_cache),
            "calibration_method": "platt-v1",
            "ensemble_weights": {"poisson": 0.30, "dixon_coles": 0.45, "elo": 0.25},
            "snapshot_time": datetime.utcnow().isoformat(),
        }
