"""
Smoke tests for the full intelligence pipeline.
These run WITHOUT the database — they verify pure-logic paths.
"""
import asyncio
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from datetime import date

from services.prediction_engine import (
    DailyPipeline,
    MatchFeatures,
    probability_to_odds,
    calculate_ev,
    ConfidenceLevel,
    DataQuality,
)
from services.optimizer import LongBetOptimizer, Selection
from services.ai_gateway import AIRouter
from services.normalization import TeamResolver, CompetitionResolver
from services.fixture_resolver import (
    FixtureDiscoveryService,
    FixtureSourceConfig,
    FixtureMatcher,
    SourceFixture,
)


def test_probability_helpers():
    """Verify probability math."""
    assert abs(probability_to_odds(0.5) - 2.0) < 0.01
    assert abs(probability_to_odds(0.25) - 4.0) < 0.01
    assert abs(calculate_ev(0.6, 2.0) - 0.2) < 0.01
    print("  probability helpers OK")


def test_team_resolver():
    """Team identity resolution."""
    resolver = TeamResolver()
    # Use real aliases that exist
    result = resolver.resolve("Man United")
    assert result is not None
    assert result.canonical_name is not None
    print("  team resolver OK")


def test_competition_resolver():
    """Competition resolution."""
    resolver = CompetitionResolver()
    result = resolver.resolve("EPL")
    assert result is not None
    assert result.canonical_name is not None
    print("  competition resolver OK")


def test_fixture_matcher():
    """Fixture identity matching across sources."""
    matcher = FixtureMatcher()
    from datetime import datetime, timezone
    kickoff = datetime(2026, 8, 29, 15, 0, 0, tzinfo=timezone.utc)

    src1 = SourceFixture(
        source_name="source_a",
        source_fixture_id="A1",
        home_team="Arsenal",
        away_team="Chelsea",
        competition="Premier League",
        kickoff_utc=kickoff,
    )
    src2 = SourceFixture(
        source_name="source_b",
        source_fixture_id="B2",
        home_team="Arsenal FC",
        away_team="Chelsea FC",
        competition="EPL",
        kickoff_utc=kickoff,
    )
    canonical, score = matcher.match_pair(src1, src2)
    assert canonical is not None
    assert score.confidence_score >= 0.70
    print(f"  fixture matcher OK (confidence={score.confidence_score:.2f})")


def test_prediction_engine_baseline():
    """Verify baseline prediction models work."""
    features = MatchFeatures(
        fixture_id="test1",
        home_team_id=1,
        away_team_id=2,
        home_elo=1600,
        away_elo=1500,
        elo_difference=100,
        home_form_points_last5=2.0,
        away_form_points_last5=1.5,
        home_goals_scored_avg5=1.8,
        away_goals_scored_avg5=1.2,
        home_goals_conceded_avg5=1.0,
        away_goals_conceded_avg5=1.3,
        home_btts_rate=0.60,
        away_btts_rate=0.55,
        home_clean_sheet_rate=0.40,
        away_clean_sheet_rate=0.30,
        home_failed_to_score_rate=0.20,
        away_failed_to_score_rate=0.30,
        league_avg_goals=2.7,
        league_tier="tier_1",
        home_sample_size=30,
        away_sample_size=30,
    )

    from services.prediction_engine import PredictionEngine
    engine = PredictionEngine()
    result = engine.predict_1x2(features)
    assert result.probability > 0 and result.probability < 1
    assert len(result.models) > 0
    print(f"  1x2 prediction: home_win={result.probability:.2%}")

    btts = engine.predict_btts(features)
    assert btts.probability > 0
    print(f"  BTTS prediction: {btts.probability:.2%}")

    over = engine.predict_goals_over(features, threshold=2.5)
    assert over.probability > 0
    print(f"  Over 2.5 prediction: {over.probability:.2%}")


def test_longbet_optimizer():
    """Test accumulator generation."""
    optimizer = LongBetOptimizer()
    selections = [
        Selection(
            selection_id=f"sel_{i}",
            fixture_id=f"fix_{i}",
            home_team=f"Home{i}",
            away_team=f"Away{i}",
            market="match_winner",
            selection="home_win",
            probability=0.65 + (i * 0.02),
            fair_odds=1.5,
            available_odds=1.6,
            confidence="high",
            data_quality="a",
            has_value=True,
            edge=5.0,
            expected_value=0.05,
        )
        for i in range(5)
    ]

    safe = optimizer.generate_safe_slip(selections, size=3)
    assert len(safe.selections) == 3
    assert safe.combined_odds > 1
    assert 0 < safe.combined_probability < 1
    print(f"  SAFE slip: {len(safe.selections)} picks, odds={safe.combined_odds:.2f}, prob={safe.combined_probability:.2%}")

    slips = optimizer.generate_all_slips(selections)
    assert "safe" in slips
    assert "balanced" in slips
    assert "value" in slips
    print(f"  Generated {len(slips)} slip types")


async def test_daily_pipeline_dry_run():
    """End-to-end dry run with no API keys (should still produce output from defaults)."""
    pipeline = DailyPipeline(api_keys={})  # No API keys
    # Override to skip actual HTTP source calls
    pipeline.discovery_service.sources = []  # No sources registered

    summary = await pipeline.run(
        target_date=date.today(),
        generate_predictions=True,
        generate_longbets=True,
        run_ai=False,
    )
    # With no sources, fixtures = 0, predictions = 0
    assert summary.fixtures_discovered == 0
    print(f"  dry run OK: {summary.fixtures_discovered} fixtures, "
          f"{summary.predictions_generated} predictions, "
          f"{summary.longbets_generated} slips")


def test_ai_router_local_fallback():
    """AI router falls back to local rules when no key."""
    import asyncio
    router = AIRouter()
    response = asyncio.run(router.analyze("test", {"fixtures": []}))
    assert response.success
    assert response.content  # Some content returned
    print(f"  AI router fallback: provider={response.provider}")


def main():
    print("Running smoke tests...")
    test_probability_helpers()
    test_team_resolver()
    test_competition_resolver()
    test_fixture_matcher()
    test_prediction_engine_baseline()
    test_longbet_optimizer()
    test_ai_router_local_fallback()
    asyncio.run(test_daily_pipeline_dry_run())
    print("\nAll smoke tests passed.")


if __name__ == "__main__":
    main()
