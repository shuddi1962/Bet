"""
Freshness Engine

Tracks data freshness across all data types.
"""
from typing import Dict, Optional
from datetime import datetime, timezone
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


class DataFreshnessEngine:
    """
    Comprehensive data freshness tracking.
    """

    MAX_AGES = {
        "odds": 30,
        "lineups": 180,
        "injuries": 2880,
        "fixtures": 2880,
        "results": 240,
        "statistics": 240,
        "referee": 4320,
        "h2h": 4320,
        "weather": 360,
    }

    def freshness_score(
        self,
        last_updated: Optional[datetime],
        data_type: str,
        fixture_kickoff: Optional[datetime] = None
    ) -> Dict:
        """Calculate freshness score for a single data type."""
        if last_updated is None:
            return {
                "score": 0,
                "level": "missing",
                "age_minutes": None,
                "max_age_minutes": self.MAX_AGES.get(data_type, 60),
            }

        now = datetime.now(timezone.utc)
        if last_updated.tzinfo is None:
            last_updated = last_updated.replace(tzinfo=timezone.utc)

        age_minutes = (now - last_updated).total_seconds() / 60
        max_age = self.MAX_AGES.get(data_type, 60)

        # Cap at time to kickoff
        if fixture_kickoff:
            if fixture_kickoff.tzinfo is None:
                fixture_kickoff = fixture_kickoff.replace(tzinfo=timezone.utc)
            minutes_to_kickoff = (fixture_kickoff - now).total_seconds() / 60
            if minutes_to_kickoff > 0 and minutes_to_kickoff < age_minutes:
                age_minutes = minutes_to_kickoff

        ratio = age_minutes / max_age if max_age > 0 else 1

        if ratio <= 0.25:
            score, level = 100, "excellent"
        elif ratio <= 0.50:
            score, level = 90, "good"
        elif ratio <= 0.75:
            score, level = 75, "acceptable"
        elif ratio <= 1.0:
            score, level = 50, "stale"
        elif ratio <= 2.0:
            score, level = 25, "very_stale"
        else:
            score, level = 10, "expired"

        return {
            "score": score,
            "level": level,
            "age_minutes": round(age_minutes, 1),
            "max_age_minutes": max_age,
        }

    def fixture_freshness(
        self,
        fixture_id: str,
        timestamps: Dict[str, Optional[datetime]],
        fixture_kickoff: Optional[datetime] = None
    ) -> Dict:
        """Calculate overall fixture freshness."""
        scores = {}
        levels = {}
        oldest_type = None
        oldest_age = 0

        for data_type, timestamp in timestamps.items():
            result = self.freshness_score(timestamp, data_type, fixture_kickoff)
            scores[data_type] = result["score"]
            levels[data_type] = result["level"]
            if result["age_minutes"] and result["age_minutes"] > oldest_age:
                oldest_age = result["age_minutes"]
                oldest_type = data_type

        valid = [s for s in scores.values() if s > 0]
        overall = sum(valid) / len(valid) if valid else 0

        return {
            "fixture_id": fixture_id,
            "overall_score": round(overall, 1),
            "oldest_data_type": oldest_type,
            "oldest_data_age_minutes": round(oldest_age, 1) if oldest_type else None,
            "by_type": levels,
            "scores": scores,
        }
