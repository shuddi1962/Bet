"""
Fixture Identity Engine - Cross-Source Fixture Matching

Maps the same fixture across multiple sources to a single canonical fixture ID.
This is the #1 critical system for data reliability.
"""
from typing import Optional, Dict, List, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import logging
import hashlib
from difflib import SequenceMatcher

logger = logging.getLogger(__name__)


class MatchConfidence(Enum):
    CERTAIN = "certain"      # 0.99+
    STRONG = "strong"         # 0.95+
    PROBABLE = "probable"     # 0.85+
    POSSIBLE = "possible"     # 0.70+
    UNLIKELY = "unlikely"    # <0.70


class ConflictType(Enum):
    NONE = "none"
    KICKOFF_TIME = "kickoff_time_mismatch"
    TEAM_REVERSAL = "team_reversal_detected"
    HOME_AWAY_SWAP = "home_away_swap"
    COMPETITION_MISMATCH = "competition_mismatch"
    DATE_MISMATCH = "date_mismatch"
    DUPLICATE = "duplicate"
    TEAM_NAME_CONFLICT = "team_name_conflict"


@dataclass
class SourceFixture:
    """A fixture record from a single source."""
    source_name: str
    source_id: str
    external_id: str
    external_url: Optional[str] = None

    home_team_name: str = ""
    away_team_name: str = ""
    home_team_resolved_id: Optional[int] = None
    away_team_resolved_id: Optional[int] = None

    kickoff_date: str = ""          # YYYY-MM-DD
    kickoff_time: str = ""          # HH:MM (UTC)
    kickoff_datetime: Optional[datetime] = None

    competition_name: str = ""
    competition_resolved_id: Optional[int] = None
    round: Optional[str] = None
    matchday: Optional[int] = None
    venue: Optional[str] = None

    home_score: Optional[int] = None
    away_score: Optional[int] = None

    raw_payload: Optional[dict] = None

    def to_dict(self) -> dict:
        return {
            "source": self.source_name,
            "external_id": self.external_id,
            "home": self.home_team_name,
            "away": self.away_team_name,
            "kickoff": f"{self.kickoff_date} {self.kickoff_time}",
            "competition": self.competition_name,
        }


@dataclass
class MatchScore:
    """Result of comparing two fixture records."""
    total_score: float  # 0.0 to 1.0
    confidence: MatchConfidence
    needs_review: bool

    home_team_score: float = 0.0
    away_team_score: float = 0.0
    date_score: float = 0.0
    time_score: float = 0.0
    competition_score: float = 0.0
    round_score: float = 0.0

    home_away_reversed: bool = False
    conflict_type: ConflictType = ConflictType.NONE
    conflict_details: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "total_score": round(self.total_score, 3),
            "confidence": self.confidence.value,
            "needs_review": self.needs_review,
            "home_team_score": round(self.home_team_score, 3),
            "away_team_score": round(self.away_team_score, 3),
            "date_score": round(self.date_score, 3),
            "time_score": round(self.time_score, 3),
            "competition_score": round(self.competition_score, 3),
            "home_away_reversed": self.home_away_reversed,
            "conflict_type": self.conflict_type.value,
        }


@dataclass
class CanonicalFixture:
    """A canonical fixture combining data from all sources."""
    canonical_id: str  # UUID
    sources: List[SourceFixture] = field(default_factory=list)

    home_team_id: int = 0
    away_team_id: int = 0
    home_team_name: str = ""
    away_team_name: str = ""

    competition_id: int = 0
    competition_name: str = ""

    kickoff_utc: Optional[datetime] = None
    timezone: str = "UTC"

    round: Optional[str] = None
    matchday: Optional[int] = None
    venue: Optional[str] = None

    reconciliation_confidence: float = 0.0
    needs_review: bool = False
    review_notes: str = ""
    conflicts: List[ConflictType] = field(default_factory=list)

    best_source: str = ""
    best_source_id: str = ""

    def get_source_names(self) -> List[str]:
        return [s.source_name for s in self.sources]

    def sources_agree_on_time(self) -> bool:
        times = set()
        for s in self.sources:
            if s.kickoff_time:
                times.add(s.kickoff_time)
        return len(times) <= 1

    def sources_agree_on_teams(self) -> bool:
        homes = set()
        aways = set()
        for s in self.sources:
            if s.home_team_resolved_id:
                homes.add(s.home_team_resolved_id)
            if s.away_team_resolved_id:
                aways.add(s.away_team_resolved_id)
        return len(homes) == 1 and len(aways) == 1


class FixtureMatcher:
    """
    Cross-source fixture matching algorithm.

    Compares fixtures across sources and calculates match confidence.
    Respects team canonical IDs, kickoff times, and competition.
    """

    # Weights for each field
    WEIGHTS = {
        "home_team": 0.25,
        "away_team": 0.25,
        "date": 0.20,
        "time": 0.10,
        "competition": 0.15,
        "round": 0.05,
    }

    # Time tolerance in minutes
    TIME_TOLERANCE = 90  # 90 minutes tolerance for kickoff time

    def __init__(
        self,
        team_resolver,        # TeamResolver instance
        competition_resolver,  # CompetitionResolver instance
        fuzzy_threshold: float = 0.85,
        time_tolerance_minutes: int = 90,
    ):
        self.team_resolver = team_resolver
        self.competition_resolver = competition_resolver
        self.fuzzy_threshold = fuzzy_threshold
        self.time_tolerance = timedelta(minutes=time_tolerance_minutes)

    def resolve_fixture(self, fixture: SourceFixture) -> SourceFixture:
        """Resolve all fields in a source fixture."""
        # Resolve teams
        home_res = self.team_resolver.resolve(fixture.home_team_name)
        away_res = self.team_resolver.resolve(fixture.away_team_name)

        if home_res:
            fixture.home_team_resolved_id = home_res.canonical_id
            fixture.home_team_name = home_res.canonical_name
        if away_res:
            fixture.away_team_resolved_id = away_res.canonical_id
            fixture.away_team_name = away_res.canonical_name

        # Resolve competition
        comp_res = self.competition_resolver.resolve(fixture.competition_name)
        if comp_res:
            fixture.competition_resolved_id = comp_res.canonical_id
            fixture.competition_name = comp_res.name

        # Parse kickoff datetime
        if fixture.kickoff_date:
            try:
                if fixture.kickoff_time:
                    dt_str = f"{fixture.kickoff_date} {fixture.kickoff_time}"
                    fixture.kickoff_datetime = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
                else:
                    fixture.kickoff_datetime = datetime.fromisoformat(fixture.kickoff_date)
            except (ValueError, TypeError):
                pass

        return fixture

    def calculate_match_score(
        self,
        fixture1: SourceFixture,
        fixture2: SourceFixture
    ) -> MatchScore:
        """
        Calculate match confidence between two fixture records.
        Returns score 0.0 to 1.0 where 1.0 = exact match.
        """
        scores = {}

        # === HOME TEAM ===
        if fixture1.home_team_resolved_id and fixture2.home_team_resolved_id:
            if fixture1.home_team_resolved_id == fixture2.home_team_resolved_id:
                scores["home_team"] = 1.0
            else:
                scores["home_team"] = 0.0
        else:
            # Fall back to fuzzy name matching
            home_score = SequenceMatcher(
                None,
                self._norm_team(fixture1.home_team_name),
                self._norm_team(fixture2.home_team_name)
            ).ratio()
            scores["home_team"] = home_score

        # === AWAY TEAM ===
        if fixture1.away_team_resolved_id and fixture2.away_team_resolved_id:
            if fixture1.away_team_resolved_id == fixture2.away_team_resolved_id:
                scores["away_team"] = 1.0
            else:
                scores["away_team"] = 0.0
        else:
            away_score = SequenceMatcher(
                None,
                self._norm_team(fixture1.away_team_name),
                self._norm_team(fixture2.away_team_name)
            ).ratio()
            scores["away_team"] = away_score

        # === CHECK FOR HOME/AWAY REVERSAL ===
        home_away_reversed = False
        if scores["home_team"] < self.fuzzy_threshold and scores["away_team"] < self.fuzzy_threshold:
            # Check if teams are swapped
            reversed_home = SequenceMatcher(
                None,
                self._norm_team(fixture1.home_team_name),
                self._norm_team(fixture2.away_team_name)
            ).ratio()
            reversed_away = SequenceMatcher(
                None,
                self._norm_team(fixture1.away_team_name),
                self._norm_team(fixture2.home_team_name)
            ).ratio()

            if reversed_home >= self.fuzzy_threshold and reversed_away >= self.fuzzy_threshold:
                home_away_reversed = True
                # Swap scores
                scores["home_team"] = reversed_home
                scores["away_team"] = reversed_away

        # === DATE ===
        if fixture1.kickoff_date and fixture2.kickoff_date:
            if fixture1.kickoff_date == fixture2.kickoff_date:
                scores["date"] = 1.0
            else:
                try:
                    d1 = datetime.fromisoformat(fixture1.kickoff_date)
                    d2 = datetime.fromisoformat(fixture2.kickoff_date)
                    days_diff = abs((d1 - d2).days)
                    if days_diff == 0:
                        scores["date"] = 1.0
                    elif days_diff == 1:
                        scores["date"] = 0.5  # Possible postponement/rearrangement
                    else:
                        scores["date"] = 0.0
                except (ValueError, TypeError):
                    scores["date"] = 0.5
        else:
            scores["date"] = 0.5

        # === TIME ===
        if fixture1.kickoff_time and fixture2.kickoff_time:
            if fixture1.kickoff_time == fixture2.kickoff_time:
                scores["time"] = 1.0
            else:
                try:
                    t1 = datetime.strptime(fixture1.kickoff_time, "%H:%M")
                    t2 = datetime.strptime(fixture2.kickoff_time, "%H:%M")
                    diff_minutes = abs((t1 - t2).total_seconds() / 60)
                    if diff_minutes <= 15:
                        scores["time"] = 1.0
                    elif diff_minutes <= 60:
                        scores["time"] = 0.8
                    elif diff_minutes <= 90:
                        scores["time"] = 0.5
                    else:
                        scores["time"] = 0.0
                except ValueError:
                    scores["time"] = 0.5
        else:
            scores["time"] = 0.5

        # === COMPETITION ===
        if fixture1.competition_resolved_id and fixture2.competition_resolved_id:
            if fixture1.competition_resolved_id == fixture2.competition_resolved_id:
                scores["competition"] = 1.0
            else:
                scores["competition"] = 0.0
        else:
            comp_score = SequenceMatcher(
                None,
                self._norm_team(fixture1.competition_name),
                self._norm_team(fixture2.competition_name)
            ).ratio()
            scores["competition"] = comp_score

        # === ROUND ===
        if fixture1.round and fixture2.round:
            if fixture1.round == fixture2.round:
                scores["round"] = 1.0
            else:
                scores["round"] = 0.0
        else:
            scores["round"] = 0.5

        # === CALCULATE WEIGHTED TOTAL ===
        total = sum(scores[k] * w for k, w in self.WEIGHTS.items() if k in scores)

        # === DETERMINE CONFLICTS ===
        conflicts = []
        conflict_type = ConflictType.NONE
        conflict_details = {}

        if home_away_reversed:
            conflicts.append(ConflictType.HOME_AWAY_SWAP)
            conflict_type = ConflictType.TEAM_REVERSAL
            conflict_details["reversal"] = "home_away_swap_detected"

        if scores.get("date", 0) < 0.5:
            conflicts.append(ConflictType.DATE_MISMATCH)
            if conflict_type == ConflictType.NONE:
                conflict_type = ConflictType.DATE_MISMATCH

        if scores.get("time", 0) < 0.5 and scores.get("date", 0) >= 0.5:
            conflicts.append(ConflictType.KICKOFF_TIME)
            if conflict_type == ConflictType.NONE:
                conflict_type = ConflictType.KICKOFF_TIME

        if scores.get("competition", 0) < 0.5:
            conflicts.append(ConflictType.COMPETITION_MISMATCH)
            if conflict_type == ConflictType.NONE:
                conflict_type = ConflictType.COMPETITION_MISMATCH

        # === DETERMINE CONFIDENCE ===
        if total >= 0.99:
            confidence = MatchConfidence.CERTAIN
        elif total >= 0.95:
            confidence = MatchConfidence.STRONG
        elif total >= 0.85:
            confidence = MatchConfidence.PROBABLE
        elif total >= 0.70:
            confidence = MatchConfidence.POSSIBLE
        else:
            confidence = MatchConfidence.UNLIKELY

        needs_review = total < 0.85 or len(conflicts) > 0

        return MatchScore(
            total_score=total,
            confidence=confidence,
            needs_review=needs_review,
            home_team_score=scores.get("home_team", 0),
            away_team_score=scores.get("away_team", 0),
            date_score=scores.get("date", 0),
            time_score=scores.get("time", 0),
            competition_score=scores.get("competition", 0),
            round_score=scores.get("round", 0),
            home_away_reversed=home_away_reversed,
            conflict_type=conflict_type,
            conflict_details=conflict_details,
        )

    def _norm_team(self, name: str) -> str:
        """Normalize team name for comparison."""
        if not name:
            return ""
        n = name.lower().strip()
        n = n.replace(" fc", "").replace(" f.c.", "").replace(" cf", "")
        n = n.replace(" utd", " united").replace(" utd.", " united")
        return " ".join(n.split())

    def generate_canonical_id(
        self,
        home_team_id: int,
        away_team_id: int,
        kickoff_date: str
    ) -> str:
        """Generate a deterministic canonical fixture ID."""
        parts = sorted([str(home_team_id), str(away_team_id)])
        parts.append(kickoff_date)
        combined = "_".join(parts)
        return hashlib.md5(combined.encode()).hexdigest()[:12]

    def merge_fixtures(
        self,
        fixtures: List[SourceFixture]
    ) -> CanonicalFixture:
        """
        Merge multiple source fixtures into a single canonical fixture.
        Takes the most authoritative data from each source.
        """
        if not fixtures:
            return CanonicalFixture(canonical_id="")

        # Sort by source priority (official first)
        priority_order = ["official", "licensed", "api", "secondary"]
        sorted_fixtures = sorted(
            fixtures,
            key=lambda f: (
                priority_order.index(f.source_name) if f.source_name in priority_order else 99,
                0
            )
        )

        # Use best fixture as template
        best = sorted_fixtures[0]

        canonical = CanonicalFixture(
            canonical_id=self.generate_canonical_id(
                best.home_team_resolved_id or 0,
                best.away_team_resolved_id or 0,
                best.kickoff_date
            ),
            sources=fixtures,
            home_team_id=best.home_team_resolved_id or 0,
            away_team_id=best.away_team_resolved_id or 0,
            home_team_name=best.home_team_name,
            away_team_name=best.away_team_name,
            competition_id=best.competition_resolved_id or 0,
            competition_name=best.competition_name,
            kickoff_utc=best.kickoff_datetime,
            round=best.round,
            matchday=best.matchday,
            venue=best.venue,
            best_source=best.source_name,
            best_source_id=best.external_id,
        )

        # Collect conflicts
        canonical.conflicts = self._detect_conflicts(fixtures)

        # Calculate reconciliation confidence
        if len(fixtures) == 1:
            canonical.reconciliation_confidence = 0.5
            canonical.needs_review = True
            canonical.review_notes = "Single source - low confidence"
        else:
            scores = []
            for i, f1 in enumerate(fixtures):
                for f2 in fixtures[i+1:]:
                    score = self.calculate_match_score(f1, f2)
                    scores.append(score.total_score)
            canonical.reconciliation_confidence = sum(scores) / len(scores) if scores else 1.0
            canonical.needs_review = canonical.reconciliation_confidence < 0.85

        if canonical.conflicts:
            canonical.needs_review = True

        return canonical

    def _detect_conflicts(self, fixtures: List[SourceFixture]) -> List[ConflictType]:
        """Detect conflicts among fixtures."""
        conflicts = []
        times = set()
        dates = set()

        for f in fixtures:
            if f.kickoff_date:
                dates.add(f.kickoff_date)
            if f.kickoff_time:
                times.add(f.kickoff_time)

        if len(dates) > 1:
            conflicts.append(ConflictType.DATE_MISMATCH)
        if len(times) > 1:
            conflicts.append(ConflictType.KICKOFF_TIME)

        # Check team consistency
        home_ids = set(f.home_team_resolved_id for f in fixtures if f.home_team_resolved_id)
        away_ids = set(f.away_team_resolved_id for f in fixtures if f.away_team_resolved_id)

        if len(home_ids) > 1 or len(away_ids) > 1:
            conflicts.append(ConflictType.TEAM_NAME_CONFLICT)

        return conflicts
