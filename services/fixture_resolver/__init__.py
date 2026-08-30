"""
Fixture Resolver Package
"""
from services.fixture_resolver.fixture_matcher import (
    FixtureMatcher,
    FixtureMatcher as FixtureIdentityEngine,
    SourceFixture,
    MatchScore,
    CanonicalFixture,
    MatchConfidence,
    ConflictType,
)
from services.fixture_resolver.discovery_service import (
    FixtureDiscoveryService,
    FixtureSourceConfig,
    DiscoveryResult,
    DiscoveryStatus,
)

__all__ = [
    "FixtureMatcher",
    "FixtureIdentityEngine",
    "SourceFixture",
    "MatchScore",
    "CanonicalFixture",
    "MatchConfidence",
    "ConflictType",
    "FixtureDiscoveryService",
    "FixtureSourceConfig",
    "DiscoveryResult",
    "DiscoveryStatus",
]
