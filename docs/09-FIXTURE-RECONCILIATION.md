# 09 - Fixture Reconciliation Specification

## Document Info
- **Version**: 1.0
- **Date**: 2026-08-29
- **Status**: APPROVED

---

## 1. Fixture Identity Problem

### 1.1 The Challenge

Same fixture appears differently across sources:

```
ESPN:      "Arsenal vs Chelsea"
FotMob:    "Arsenal FC vs Chelsea FC"
SofaScore: "Arsenal - Chelsea"     (home indicator)
Flashscore:"Arsenal : Chelsea"
Official:  "Arsenal v Chelsea"
           "29 Aug 2026, 17:30"
           "Premier League"
```

### 1.2 Goals

1. **Match detection** - Identify when multiple sources describe same fixture
2. **Conflict resolution** - Handle differing information
3. **Identity stability** - Never accidentally merge different fixtures
4. **Human review** - Flag uncertain matches for manual review

---

## 2. Matching Algorithm

### 2.1 Matching Fields

| Field | Weight | Match Method |
|-------|--------|--------------|
| Home Team | 0.25 | Canonical ID + fuzzy name |
| Away Team | 0.25 | Canonical ID + fuzzy name |
| Date | 0.20 | Within tolerance window |
| Time | 0.15 | Within tolerance (30 min default) |
| Competition | 0.10 | Canonical ID |
| Venue | 0.05 | Fuzzy match |

### 2.2 Matching Algorithm

```python
class FixtureMatcher:
    def __init__(
        self,
        team_resolver: TeamResolver,
        competition_resolver: CompetitionResolver,
        time_tolerance_minutes: int = 60,
        name_fuzzy_threshold: float = 0.85
    ):
        self.team_resolver = team_resolver
        self.comp_resolver = competition_resolver
        self.time_tolerance = timedelta(minutes=time_tolerance_minutes)
        self.name_threshold = name_fuzzy_threshold

    def calculate_match_score(
        self,
        source1: dict,
        source2: dict
    ) -> MatchScore:
        """
        Calculate match confidence between two fixture records.
        Returns score 0-1 where 1 = exact match.
        """
        scores = {}

        # Team matching
        home1 = self.team_resolver.resolve(source1.get("home_team"))
        home2 = self.team_resolver.resolve(source2.get("home_team"))
        scores["home_team"] = self._team_match_score(home1, home2)

        away1 = self.team_resolver.resolve(source1.get("away_team"))
        away2 = self.team_resolver.resolve(source2.get("away_team"))
        scores["away_team"] = self._team_match_score(away1, away2)

        # Check for home/away reversal
        reversed_match = (
            scores["home_team"] < self.name_threshold and
            scores["away_team"] < self.name_threshold and
            self._team_match_score(home1, away2) >= self.name_threshold and
            self._team_match_score(away1, home2) >= self.name_threshold
        )

        if reversed_match:
            scores["home_team"] = scores["away_team"] = 0.0
            scores["reversal_detected"] = True

        # Date matching
        date1 = self._parse_date(source1.get("date"))
        date2 = self._parse_date(source2.get("date"))
        scores["date"] = self._date_match_score(date1, date2)

        # Time matching
        time1 = self._parse_time(source1.get("time"))
        time2 = self._parse_time(source2.get("time"))
        scores["time"] = self._time_match_score(time1, time2, date1, date2)

        # Competition matching
        comp1 = self.comp_resolver.resolve(source1.get("competition"))
        comp2 = self.comp_resolver.resolve(source2.get("competition"))
        scores["competition"] = self._comp_match_score(comp1, comp2)

        # Weights
        weights = {
            "home_team": 0.25,
            "away_team": 0.25,
            "date": 0.20,
            "time": 0.15,
            "competition": 0.10,
            "venue": 0.05
        }

        # Calculate weighted score
        total_score = sum(
            scores.get(field, 0) * weight
            for field, weight in weights.items()
            if field in scores
        )

        return MatchScore(
            total_score=round(total_score, 3),
            components=scores,
            confidence=self._score_to_confidence(total_score),
            needs_review=total_score < 0.85,
            match_type=self._classify_match(scores)
        )

    def _team_match_score(self, team1: Team, team2: Team) -> float:
        """Match score for teams."""
        if team1 is None or team2 is None:
            return 0.0

        if team1.id == team2.id:
            return 1.0

        # Fuzzy name match
        name_score = self._fuzzy_match(
            team1.canonical_name,
            team2.canonical_name
        )

        # Short name match
        short_score = self._fuzzy_match(
            team1.short_name,
            team2.short_name
        )

        return max(name_score, short_score)
```

### 2.3 Confidence Classification

```python
def _score_to_confidence(score: float) -> str:
    if score >= 0.99:
        return "certain"
    elif score >= 0.95:
        return "strong"
    elif score >= 0.85:
        return "probable"
    elif score >= 0.70:
        return "possible"
    else:
        return "unlikely"
```

---

## 3. Conflict Resolution

### 3.1 Conflict Types

| Type | Description | Resolution |
|------|-------------|------------|
| `team_name` | Different team names | Use canonical ID |
| `kickoff_time` | Different times | Official > Licensed > API > Web |
| `competition` | Different competitions | Manual review |
| `date` | Different dates | Manual review (postponement?) |
| `home_away` | Reversed teams | Detect and correct |
| `duplicate` | Same fixture twice | Keep best match |

### 3.2 Conflict Resolution Logic

```python
class ConflictResolver:
    SOURCE_PRIORITY = {
        "official_league": 1,
        "official_club": 2,
        "licensed_provider": 3,
        "reliable_api": 4,
        "secondary_source": 5
    }

    def resolve_conflicts(
        self,
        matches: List[FixtureMatch]
    ) -> ResolvedFixture:
        """
        Resolve conflicts between matched fixtures.
        """
        # Group by canonical fixture
        groups = self._group_by_fixture(matches)

        resolved = []
        for group in groups:
            # Get best source for each field
            resolved_fields = {
                "home_team": self._resolve_team_field(group, "home"),
                "away_team": self._resolve_team_field(group, "away"),
                "kickoff": self._resolve_time_field(group),
                "competition": self._resolve_comp_field(group),
                "venue": self._resolve_venue_field(group)
            }

            # Calculate overall confidence
            confidence = self._calculate_resolved_confidence(resolved_fields)

            resolved.append({
                "fields": resolved_fields,
                "confidence": confidence,
                "conflicts": self._identify_conflicts(group),
                "needs_review": confidence < 0.90
            })

        return resolved

    def _resolve_time_field(self, group: List) -> ResolvedField:
        """
        Resolve kickoff time conflicts.
        Priority: Official > Highest priority source > Median time
        """
        times = [(s.kickoff, s.source_priority) for s in group if s.kickoff]

        if not times:
            return ResolvedField(value=None, source=None, conflict=True)

        # Sort by priority
        times.sort(key=lambda x: x[1])

        # Check if times are within tolerance
        if len(times) > 1:
            time_diffs = [
                abs((times[i][0] - times[0][0]).total_seconds())
                for i in range(1, len(times))
            ]

            if any(d > 1800 for d in time_diffs):  # 30 min
                return ResolvedField(
                    value=times[0][0],
                    source=times[0][1],
                    conflict=True,
                    conflict_type="kickoff_time_mismatch"
                )

        return ResolvedField(
            value=times[0][0],
            source=times[0][1],
            conflict=False
        )
```

---

## 4. Team Name Resolution

### 4.1 Resolution Process

```python
class TeamResolver:
    def __init__(self, db: Database):
        self.db = db
        self.alias_cache = {}
        self._load_aliases()

    def resolve(self, name: str) -> Optional[Team]:
        """
        Resolve team name to canonical team.
        """
        if not name:
            return None

        normalized = self._normalize(name)

        # Check cache
        if normalized in self.alias_cache:
            return self.alias_cache[normalized]

        # Try exact match on canonical name
        team = self.db.teams.find_one(canonical_name=normalized)
        if team:
            return team

        # Try short name
        team = self.db.teams.find_one(short_name=normalized)
        if team:
            return team

        # Try aliases
        alias = self.db.team_aliases.find_one(alias=normalized)
        if alias:
            return self.db.teams.find_by_id(alias.team_id)

        # Fuzzy match on canonical names
        candidates = self.db.teams.find_all()
        best_match = None
        best_score = 0

        for team in candidates:
            score = self._fuzzy_match(normalized, team.canonical_name)
            if score > best_score and score >= 0.85:
                best_score = score
                best_match = team

        return best_match

    def _normalize(self, name: str) -> str:
        """Normalize team name."""
        # Lowercase
        name = name.lower()

        # Common replacements
        replacements = {
            " fc": "",
            " f.c.": "",
            " afc": "",
            " fc": "",
            " utd": "",
            " utd": "",
            " fk": "",
            " vs ": " v ",
            " - ": " v ",
            " : ": " v ",
            " vs. ": " v ",
        }

        for old, new in replacements.items():
            name = name.replace(old, new)

        # Remove extra spaces
        name = " ".join(name.split())

        return name.strip()
```

---

## 5. Output Format

### 5.1 Canonical Fixture

```python
{
    "canonical_id": "uuid",
    "canonical_name": "Arsenal v Chelsea",

    "home_team": {
        "id": 123,
        "canonical_name": "Arsenal",
        "sources_matched": ["espn", "sofascore", "official"]
    },

    "away_team": {
        "id": 456,
        "canonical_name": "Chelsea",
        "sources_matched": ["espn", "sofascore", "official"]
    },

    "kickoff": {
        "utc": "2026-08-29T16:30:00Z",
        "timezone": "Africa/Lagos",
        "sources_agree": true,
        "official_source": "premierleague"
    },

    "competition": {
        "id": 1,
        "name": "Premier League",
        "tier": "tier_1"
    },

    "sources": [
        {
            "source": "espn",
            "external_id": "espn-123456",
            "external_name": "Arsenal vs Chelsea",
            "match_score": 0.98
        },
        {
            "source": "sofascore",
            "external_id": "ss-789012",
            "external_name": "Arsenal - Chelsea",
            "match_score": 0.99
        }
    ],

    "reconciliation": {
        "confidence": 0.98,
        "conflicts": [],
        "needs_review": false,
        "resolved_at": "2026-08-29T10:00:00Z"
    }
}
```

---

## 6. Document History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-08-29 | System | Initial specification |

---

## 7. Related Documents

- [01-MASTER-ARCHITECTURE.md](01-MASTER-ARCHITECTURE.md)
- [02-DATA-SOURCE-AND-LICENSING.md](02-DATA-SOURCE-AND-LICENSING.md)
- [03-DATABASE-SCHEMA.md](03-DATABASE-SCHEMA.md)
