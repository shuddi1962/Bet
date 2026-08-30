"""Football Intelligence - LongBet Optimizer"""
from __future__ import annotations
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Any, Optional
from datetime import datetime
from enum import Enum
import random


class SlipType(str, Enum):
    CONSERVATIVE = "conservative"
    BALANCED = "balanced"
    VALUE = "value"
    GOALS = "goals"
    CORNERS = "corners"
    CARDS = "cards"
    CUSTOM = "custom"


@dataclass
class LongBetCandidate:
    fixture_id: str
    market: str
    selection: str
    probability: float
    fair_odds: float
    market_odds: float
    ev: float
    edge: float
    confidence: str
    data_quality: str
    status: str
    correlation_key: str = ""


@dataclass
class LongBetSlip:
    slip_id: str
    slip_type: str
    selections: List[Dict[str, Any]]
    joint_probability: float
    combined_odds: float
    expected_value: float
    risk: str
    warnings: List[str]
    created_at: str
    estimated_return: Optional[float] = None
    stake_unit: float = 1.0


class LongBetOptimizer:
    CORRELATION_MATRIX = {
        ("HOME_WIN", "BTTS_YES"): 0.45,
        ("HOME_WIN", "OVER_25"): 0.50,
        ("AWAY_WIN", "BTTS_YES"): 0.40,
        ("AWAY_WIN", "OVER_25"): 0.42,
        ("DRAW", "UNDER_25"): 0.35,
        ("BTTS_YES", "OVER_25"): 0.70,
        ("HOME_OVER_05", "HOME_WIN"): 0.65,
        ("AWAY_OVER_05", "AWAY_WIN"): 0.60,
    }

    def __init__(self, engine):
        self.engine = engine
        self._candidates: List[LongBetCandidate] = []

    def add_candidate(self, candidate: LongBetCandidate) -> None:
        self._candidates.append(candidate)

    def get_candidates(
        self, slip_type: SlipType = SlipType.BALANCED,
        max_selections: int = 5, min_probability: float = 0.50,
        min_ev: float = 0.0, max_correlation: float = 0.70,
    ) -> List[LongBetCandidate]:
        filtered = []
        for c in self._candidates:
            if c.probability < min_probability:
                continue
            if c.ev < min_ev and slip_type != SlipType.CONSERVATIVE:
                continue
            if c.status in ("PASS", "INSUFFICIENT_DATA"):
                continue
            filtered.append(c)
        if slip_type == SlipType.CONSERVATIVE:
            filtered.sort(key=lambda x: x.probability, reverse=True)
        elif slip_type == SlipType.VALUE:
            filtered.sort(key=lambda x: x.ev, reverse=True)
        elif slip_type == SlipType.GOALS:
            filtered = [c for c in filtered if "OVER" in c.market or "UNDER" in c.market]
            filtered.sort(key=lambda x: x.probability, reverse=True)
        elif slip_type == SlipType.CORNERS:
            filtered = [c for c in filtered if "CORNERS" in c.market]
        elif slip_type == SlipType.CARDS:
            filtered = [c for c in filtered if "CARDS" in c.market]
        else:
            filtered.sort(key=lambda x: x.probability * 0.6 + x.ev * 0.4, reverse=True)
        return filtered[:max_selections]

    def _get_correlation(self, a: str, b: str) -> float:
        return self.CORRELATION_MATRIX.get((a, b), self.CORRELATION_MATRIX.get((b, a), 0.15))

    def build_slips(self, candidates: List[LongBetCandidate]) -> List[LongBetSlip]:
        if not candidates:
            return []
        slips = []
        for n in [2, 3, 4, 5]:
            if n > len(candidates):
                break
            combo = candidates[:n]
            if self._total_correlation(combo) > 0.75:
                continue
            joint = self._joint_probability(combo)
            combined_odds = self._combined_odds(combo)
            ev = joint * combined_odds - 1
            risk = self._classify_risk(joint, ev, combo)
            warnings = self._warnings(combo)
            slip = LongBetSlip(
                slip_id=f"SLIP-{len(slips)+1:03d}",
                slip_type="multi",
                selections=[{"fixture": c.fixture_id, "market": c.market, "selection": c.selection, "prob": c.probability, "odds": c.market_odds} for c in combo],
                joint_probability=round(joint, 4),
                combined_odds=round(combined_odds, 2),
                expected_value=round(ev, 4),
                risk=risk,
                warnings=warnings,
                created_at=datetime.utcnow().isoformat(),
                estimated_return=round(ev * 100, 2),
            )
            slips.append(slip)
        slips.sort(key=lambda x: x.expected_value, reverse=True)
        return slips

    def _joint_probability(self, combo: List[LongBetCandidate]) -> float:
        joint = 1.0
        for i, c in enumerate(combo):
            corr_factor = 1.0
            for j in range(i):
                corr = self._get_correlation(combo[j].market, c.market)
                corr_factor *= (1 - corr)
            joint *= c.probability * corr_factor
        return max(0.0001, joint)

    def _combined_odds(self, combo: List[LongBetCandidate]) -> float:
        return round(product([c.market_odds for c in combo]), 2)

    def _total_correlation(self, combo: List[LongBetCandidate]) -> float:
        s = 0.0
        for i in range(len(combo)):
            for j in range(i + 1, len(combo)):
                s += self._get_correlation(combo[i].market, combo[j].market)
        return s / max(1, len(combo) - 1)

    def _classify_risk(self, joint: float, ev: float, combo: List[LongBetCandidate]) -> str:
        if joint < 0.05:
            return "HIGH_VARIANCE"
        if joint < 0.20:
            return "MEDIUM"
        if ev > 0.20:
            return "POSITIVE_EV"
        return "LOW"

    def _warnings(self, combo: List[LongBetCandidate]) -> List[str]:
        warnings = []
        same_fixture = len(set(c.fixture_id for c in combo))
        if same_fixture < len(combo):
            warnings.append(f"{len(combo) - same_fixture} selections from same fixture - correlation risk")
        total_corr = self._total_correlation(combo)
        if total_corr > 0.50:
            warnings.append(f"High average correlation: {total_corr:.0%} - joint probability may be overstated")
        if any(c.confidence == "LOW" for c in combo):
            warnings.append("One or more LOW-confidence selections included")
        if any(c.data_quality in ("C", "D", "INSUFFICIENT") for c in combo):
            warnings.append("Data quality below A/B in one or more selections")
        return warnings

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def product(vals: List[float]) -> float:
    r = 1.0
    for v in vals:
        r *= v
    return r
