"""
Source-Aware Discovery Service

Discovers fixtures from multiple sources, normalizes, and reconciles them.
This is the primary interface for the daily fixture pipeline.
"""
from typing import Dict, List, Optional, Any
from datetime import datetime, date
from dataclasses import dataclass, field
from enum import Enum
import asyncio
import logging
from services.normalization import TeamResolver, CompetitionResolver
from services.fixture_resolver import (
    FixtureMatcher,
    SourceFixture,
    CanonicalFixture,
    MatchConfidence,
)

logger = logging.getLogger(__name__)


class DiscoveryStatus(Enum):
    SUCCESS = "success"
    PARTIAL = "partial"      # Some sources succeeded
    FAILED = "failed"       # All sources failed
    NO_DATA = "no_data"     # No sources configured/enabled


@dataclass
class DiscoveryResult:
    """Result of fixture discovery from all sources."""
    status: DiscoveryStatus
    date: date
    total_discovered: int = 0
    confirmed: int = 0
    needs_review: int = 0
    unresolved: int = 0
    insufficient_data: int = 0

    fixtures: List[CanonicalFixture] = field(default_factory=list)
    unresolved_sources: List[SourceFixture] = field(default_factory=list)
    failed_sources: List[str] = field(default_factory=list)

    errors: Dict[str, str] = field(default_factory=dict)
    warnings: List[str] = field(default_factory=list)

    discovered_at: datetime = field(default_factory=datetime.utcnow)
    duration_seconds: float = 0.0

    def summary(self) -> str:
        return (
            f"Discovered {self.total_discovered} fixtures for {self.date}. "
            f"Confirmed: {self.confirmed}, Needs Review: {self.needs_review}, "
            f"Unresolved: {self.unresolved}"
        )


@dataclass
class FixtureSourceConfig:
    """Configuration for a fixture source."""
    name: str
    enabled: bool = True
    priority: int = 100
    rate_limit_rpm: int = 30
    api_key: Optional[str] = None
    base_url: Optional[str] = None


class FixtureDiscoveryService:
    """
    Discovers fixtures from multiple sources, reconciles them,
    and returns canonical fixture list.

    Usage:
        service = FixtureDiscoveryService()
        result = await service.discover(date.today())
        for fixture in result.fixtures:
            print(f"{fixture.home_team_name} vs {fixture.away_team_name}")
    """

    def __init__(
        self,
        team_resolver: TeamResolver = None,
        competition_resolver: CompetitionResolver = None,
        fuzzy_threshold: float = 0.85,
    ):
        self.team_resolver = team_resolver or TeamResolver(fuzzy_threshold=fuzzy_threshold)
        self.competition_resolver = competition_resolver or CompetitionResolver(fuzzy_threshold=fuzzy_threshold)
        self.matcher = FixtureMatcher(
            team_resolver=self.team_resolver,
            competition_resolver=self.competition_resolver,
            fuzzy_threshold=fuzzy_threshold,
        )
        self._sources: Dict[str, FixtureSourceConfig] = {}

    def register_source(self, config: FixtureSourceConfig):
        """Register a fixture source."""
        self._sources[config.name] = config
        logger.info(f"Registered fixture source: {config.name} (enabled={config.enabled})")

    async def discover(
        self,
        target_date: date,
        sources: Optional[List[str]] = None,
    ) -> DiscoveryResult:
        """
        Discover all fixtures for a given date from all enabled sources.

        Args:
            target_date: The date to discover fixtures for
            sources: Optional list of specific source names to use

        Returns:
            DiscoveryResult with canonical fixtures
        """
        start_time = datetime.utcnow()

        enabled_sources = [
            name for name, cfg in self._sources.items()
            if cfg.enabled and (sources is None or name in sources)
        ]

        if not enabled_sources:
            return DiscoveryResult(
                status=DiscoveryStatus.NO_DATA,
                date=target_date,
                errors={"general": "No enabled sources configured"},
                duration_seconds=(datetime.utcnow() - start_time).total_seconds()
            )

        # Fetch from all sources concurrently
        tasks = []
        for source_name in enabled_sources:
            task = self._fetch_from_source(source_name, target_date)
            tasks.append(task)

        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Collect all source fixtures
        all_source_fixtures: List[SourceFixture] = []
        failed = []
        errors = {}

        for source_name, result in zip(enabled_sources, results):
            if isinstance(result, Exception):
                failed.append(source_name)
                errors[source_name] = str(result)
                logger.error(f"Source {source_name} failed: {result}")
            elif result is not None:
                all_source_fixtures.extend(result)
                logger.info(f"Source {source_name}: fetched {len(result)} fixtures")

        if not all_source_fixtures:
            return DiscoveryResult(
                status=DiscoveryStatus.FAILED,
                date=target_date,
                failed_sources=failed,
                errors=errors,
                duration_seconds=(datetime.utcnow() - start_time).total_seconds()
            )

        # Resolve all fixtures
        for fixture in all_source_fixtures:
            self.matcher.resolve_fixture(fixture)

        # Group by canonical identity
        canonical_fixtures = self._reconcile(all_source_fixtures)

        # Categorize
        confirmed = [f for f in canonical_fixtures if not f.needs_review and f.reconciliation_confidence >= 0.85]
        needs_review = [f for f in canonical_fixtures if f.needs_review]
        insufficient = [f for f in canonical_fixtures if f.reconciliation_confidence < 0.50]

        status = DiscoveryStatus.SUCCESS
        if failed:
            status = DiscoveryStatus.PARTIAL
        if not canonical_fixtures:
            status = DiscoveryStatus.FAILED

        return DiscoveryResult(
            status=status,
            date=target_date,
            total_discovered=len(all_source_fixtures),
            confirmed=len(confirmed),
            needs_review=len(needs_review),
            unresolved=len([f for f in canonical_fixtures if f.reconciliation_confidence < 0.70]),
            insufficient_data=len(insufficient),
            fixtures=canonical_fixtures,
            failed_sources=failed,
            errors=errors,
            duration_seconds=(datetime.utcnow() - start_time).total_seconds()
        )

    async def _fetch_from_source(
        self,
        source_name: str,
        target_date: date
    ) -> List[SourceFixture]:
        """
        Fetch fixtures from a specific source.
        Override this method to add new sources.
        """
        # This is a stub - actual implementations would call the source APIs
        # For now, return empty list - sources are registered but not automatically fetched
        return []

    def _reconcile(
        self,
        source_fixtures: List[SourceFixture]
    ) -> List[CanonicalFixture]:
        """
        Group source fixtures into canonical fixtures.
        Uses a greedy matching algorithm.
        """
        if not source_fixtures:
            return []

        unmatched = list(source_fixtures)
        canonical_fixtures: List[CanonicalFixture] = []

        while unmatched:
            # Take the first unmatched fixture as seed
            seed = unmatched[0]
            group = [seed]
            unmatched = unmatched[1:]

            # Find all matching fixtures
            still_unmatched = []
            for candidate in unmatched:
                score = self.matcher.calculate_match_score(seed, candidate)
                if score.confidence in (MatchConfidence.CERTAIN, MatchConfidence.STRONG, MatchConfidence.PROBABLE):
                    group.append(candidate)
                else:
                    still_unmatched.append(candidate)

            unmatched = still_unmatched

            # Create canonical fixture from group
            canonical = self.matcher.merge_fixtures(group)
            canonical_fixtures.append(canonical)

        # Sort by kickoff time
        canonical_fixtures.sort(
            key=lambda f: f.kickoff_utc or datetime.max
        )

        return canonical_fixtures

    def get_discovered_count(self, result: DiscoveryResult) -> Dict[str, int]:
        """Get summary counts from discovery result."""
        return {
            "total_discovered": result.total_discovered,
            "canonical_fixtures": len(result.fixtures),
            "confirmed": result.confirmed,
            "needs_review": result.needs_review,
            "unresolved": result.unresolved,
            "insufficient_data": result.insufficient_data,
            "sources_failed": len(result.failed_sources),
        }
