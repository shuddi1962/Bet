"""
Daily Prediction Pipeline Orchestrator

Runs the complete daily workflow:
1. Discover fixtures
2. Reconcile sources
3. Build features
4. Run models
5. Calculate value
6. Generate LongBets
7. Archive daily snapshot
"""
from typing import Dict, List, Optional
from datetime import datetime, date
from dataclasses import dataclass, field
import logging
import json

from services.fixture_resolver import (
    FixtureDiscoveryService,
    FixtureSourceConfig,
    CanonicalFixture,
)
from services.normalization import TeamResolver, CompetitionResolver
from services.prediction_engine import (
    PredictionEngine,
    MatchFeatures,
    Market,
    ConfidenceLevel,
    DataQuality,
    PredictionSnapshot,
    Prediction,
    Selection,
    OddsEngine,
    PASSEngine,
    CorrelationEngine,
    MonteCarloSimulator,
    DataFreshnessEngine,
    DataFreshnessTracker,
    probability_to_odds,
    calculate_ev,
)
from services.optimizer import LongBetOptimizer, Slip
from services.ai_gateway import AIRouter

logger = logging.getLogger(__name__)


@dataclass
class DailySummary:
    """Summary of daily pipeline run."""
    date: date
    run_started_at: datetime
    run_completed_at: Optional[datetime] = None

    # Fixture discovery
    fixtures_discovered: int = 0
    fixtures_confirmed: int = 0
    fixtures_needs_review: int = 0
    fixtures_unresolved: int = 0
    fixtures_insufficient_data: int = 0

    # Predictions
    predictions_generated: int = 0
    high_confidence_predictions: int = 0
    value_opportunities: int = 0
    pass_decisions: int = 0

    # LongBet
    longbets_generated: int = 0

    # Sources
    sources_succeeded: List[str] = field(default_factory=list)
    sources_failed: List[str] = field(default_factory=list)

    # Quality
    data_quality_summary: Dict[str, int] = field(default_factory=dict)

    # Output
    canonical_fixtures: List[CanonicalFixture] = field(default_factory=list)
    predictions: List[Prediction] = field(default_factory=list)
    slips: Dict[str, Slip] = field(default_factory=dict)

    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict:
        return {
            "date": self.date.isoformat(),
            "run_started_at": self.run_started_at.isoformat(),
            "run_completed_at": self.run_completed_at.isoformat() if self.run_completed_at else None,
            "fixtures": {
                "discovered": self.fixtures_discovered,
                "confirmed": self.fixtures_confirmed,
                "needs_review": self.fixtures_needs_review,
                "unresolved": self.fixtures_unresolved,
                "insufficient_data": self.fixtures_insufficient_data,
            },
            "predictions": {
                "total": self.predictions_generated,
                "high_confidence": self.high_confidence_predictions,
                "value": self.value_opportunities,
                "pass": self.pass_decisions,
            },
            "longbets": self.longbets_generated,
            "sources": {
                "succeeded": self.sources_succeeded,
                "failed": self.sources_failed,
            },
            "errors": self.errors,
            "warnings": self.warnings,
        }


class DailyPipeline:
    """
    Daily prediction pipeline orchestrator.
    """

    def __init__(
        self,
        api_keys: Dict[str, str] = None,
        config: Dict = None,
    ):
        self.api_keys = api_keys or {}
        self.config = config or {}

        # Initialize components
        self.team_resolver = TeamResolver()
        self.competition_resolver = CompetitionResolver()
        self.discovery_service = FixtureDiscoveryService(
            team_resolver=self.team_resolver,
            competition_resolver=self.competition_resolver,
        )
        self.prediction_engine = PredictionEngine()
        self.odds_engine = OddsEngine()
        self.pass_engine = PASSEngine()
        self.correlation_engine = CorrelationEngine()
        self.freshness_engine = DataFreshnessEngine()
        self.freshness_tracker = DataFreshnessTracker()
        self.optimizer = LongBetOptimizer()
        self.simulator = MonteCarloSimulator()
        self.ai_router = AIRouter()

        # Register default sources
        self._register_default_sources()

    def _register_default_sources(self):
        """Register all configured fixture sources."""
        # Official source (highest priority)
        if self.api_keys.get("FOOTBALL_DATA_ORG"):
            self.discovery_service.register_source(FixtureSourceConfig(
                name="football-data.org",
                enabled=True,
                priority=1,
                rate_limit_rpm=10,
                api_key=self.api_keys["FOOTBALL_DATA_ORG"],
                base_url="https://api.football-data.org/v4",
            ))

        # football-data.co.uk (historical)
        self.discovery_service.register_source(FixtureSourceConfig(
            name="football-data.co.uk",
            enabled=True,
            priority=2,
            rate_limit_rpm=30,
        ))

        # Open Football
        self.discovery_service.register_source(FixtureSourceConfig(
            name="openfootball",
            enabled=False,  # Enable when configured
            priority=3,
        ))

    async def run(
        self,
        target_date: date = None,
        generate_predictions: bool = True,
        generate_longbets: bool = True,
        run_ai: bool = False,
    ) -> DailySummary:
        """
        Run the full daily pipeline.

        Args:
            target_date: Date to process (default: today)
            generate_predictions: Whether to run prediction engine
            generate_longbets: Whether to generate LongBet slips
            run_ai: Whether to call AI for explanations
        """
        target_date = target_date or date.today()
        start_time = datetime.utcnow()

        summary = DailySummary(
            date=target_date,
            run_started_at=start_time,
        )

        try:
            # === STEP 1: DISCOVER FIXTURES ===
            logger.info(f"[1/7] Discovering fixtures for {target_date}")
            discovery_result = await self.discovery_service.discover(target_date)
            summary.canonical_fixtures = discovery_result.fixtures
            summary.fixtures_discovered = discovery_result.total_discovered
            summary.fixtures_confirmed = discovery_result.confirmed
            summary.fixtures_needs_review = discovery_result.needs_review
            summary.fixtures_unresolved = discovery_result.unresolved
            summary.fixtures_insufficient_data = discovery_result.insufficient_data
            summary.sources_succeeded = list(set(
                s.source_name for s in discovery_result.fixtures for s in s.sources
            ))
            summary.sources_failed = discovery_result.failed_sources

            logger.info(
                f"  Found {len(discovery_result.fixtures)} canonical fixtures "
                f"({discovery_result.confirmed} confirmed, {discovery_result.needs_review} needs review)"
            )

            # === STEP 2: GENERATE PREDICTIONS ===
            if generate_predictions and discovery_result.fixtures:
                logger.info(f"[2/7] Generating predictions")
                predictions = await self._generate_predictions_for_fixtures(
                    discovery_result.fixtures
                )
                summary.predictions = predictions

                high_conf = sum(
                    1 for p in predictions
                    if p.confidence in (ConfidenceLevel.HIGH, ConfidenceLevel.VERY_HIGH)
                )
                value_count = sum(1 for p in predictions if p.has_value and p.edge_percentage >= 5)
                pass_count = sum(1 for p in predictions if not p.has_value)

                summary.predictions_generated = len(predictions)
                summary.high_confidence_predictions = high_conf
                summary.value_opportunities = value_count
                summary.pass_decisions = pass_count

                logger.info(
                    f"  Generated {len(predictions)} predictions "
                    f"({high_conf} high confidence, {value_count} with value)"
                )

            # === STEP 3: GENERATE LONGBETS ===
            if generate_longbets and summary.predictions:
                logger.info(f"[3/7] Generating LongBet slips")
                selections = self._predictions_to_selections(summary.predictions)
                if selections:
                    slips = self.optimizer.generate_all_slips(selections)
                    summary.slips = slips
                    summary.longbets_generated = len(slips)
                    logger.info(f"  Generated {len(slips)} LongBet slips")

            # === STEP 4: AI EXPLANATIONS (optional) ===
            if run_ai and summary.predictions:
                logger.info(f"[4/7] Generating AI explanations (optional)")
                # Would call AI here
                # Skipped by default to save quota

        except Exception as e:
            logger.error(f"Pipeline error: {e}", exc_info=True)
            summary.errors.append(str(e))

        summary.run_completed_at = datetime.utcnow()
        duration = (summary.run_completed_at - start_time).total_seconds()
        logger.info(
            f"Pipeline complete in {duration:.1f}s. "
            f"{summary.fixtures_confirmed} fixtures, "
            f"{summary.predictions_generated} predictions, "
            f"{summary.longbets_generated} slips"
        )

        return summary

    async def _generate_predictions_for_fixtures(
        self,
        fixtures: List[CanonicalFixture]
    ) -> List[Prediction]:
        """Generate predictions for all canonical fixtures."""
        predictions = []

        for fixture in fixtures:
            if fixture.reconciliation_confidence < 0.50:
                # Skip fixtures with low reconciliation confidence
                continue

            # Build features from fixture data
            features = self._build_features_for_fixture(fixture)

            # Calculate freshness
            freshness = self.freshness_engine.fixture_freshness(
                fixture.canonical_id,
                {
                    "fixtures": fixture.kickoff_utc or datetime.utcnow(),
                    "results": None,  # Not yet
                    "statistics": None,
                    "odds": None,  # Would come from odds source
                    "lineups": None,
                    "injuries": None,
                },
                fixture.kickoff_utc,
            )
            data_freshness = freshness["overall_score"]

            # Generate 1X2 prediction
            ensemble = self.prediction_engine.predict_1x2(features)

            # Determine confidence
            confidence = self.prediction_engine.calculate_confidence(
                ensemble, features, data_freshness
            )

            # Determine data quality
            data_quality = self.prediction_engine.calculate_data_quality(
                features, data_freshness
            )

            # Calculate fair odds
            fair_odds = probability_to_odds(ensemble.probability)

            # Get market odds (if available) - default 0
            market_odds = 0.0

            # Check for value
            has_value = False
            edge = 0.0
            ev = 0.0
            if market_odds > 0:
                value = self.odds_engine.analyze_value(ensemble.probability, market_odds)
                has_value = value.has_value
                edge = value.edge_pct
                ev = value.expected_value

            # Check PASS criteria
            should_pass, pass_reasons = self.pass_engine.should_pass(
                confidence_level=confidence.value,
                data_quality=data_quality.value,
                model_disagreement=ensemble.max_model_diff,
                edge_pct=edge,
                lineup_shock=False,
                probability_change=0,
                sample_size=min(features.home_sample_size, features.away_sample_size),
                odds_available=market_odds > 0,
            )

            # Create snapshot
            snapshot = PredictionSnapshot(
                snapshot_id=f"{fixture.canonical_id}_1x2_t-initial",
                fixture_id=fixture.canonical_id,
                market=Market.MATCH_WINNER,
                selection=ensemble.selection,
                snapshot_type="initial",
                minutes_before_kickoff=int(
                    (fixture.kickoff_utc - datetime.utcnow()).total_seconds() / 60
                ) if fixture.kickoff_utc else 0,
                probability=ensemble.probability,
                fair_odds=fair_odds,
                confidence=confidence,
                data_quality=data_quality,
                market_odds=market_odds,
                edge_percentage=edge,
                expected_value=ev,
                has_value=has_value,
                odds_available=market_odds > 0,
                data_freshness_score=int(data_freshness),
                models_used=[m.model_name for m in ensemble.models],
                disagreement_detected=ensemble.disagreement_detected,
            )

            # Create prediction
            prediction = Prediction(
                prediction_id=f"{fixture.canonical_id}_1x2",
                fixture_id=fixture.canonical_id,
                market=Market.MATCH_WINNER,
                selection=ensemble.selection,
                probability=ensemble.probability,
                calibrated_probability=ensemble.probability,
                fair_odds=fair_odds,
                confidence=confidence,
                data_quality=data_quality,
                data_freshness_score=int(data_freshness),
                edge_percentage=edge,
                expected_value=ev,
                has_value=has_value,
                market_odds=market_odds,
                snapshots=[snapshot],
                latest_snapshot=snapshot,
                rejection_reasons=pass_reasons if should_pass else [],
            )

            predictions.append(prediction)

            # Also generate BTTS and Over/Under predictions
            btts_ensemble = self.prediction_engine.predict_btts(features)
            if btts_ensemble.probability > 0.4:  # Only meaningful ones
                btts_fair = probability_to_odds(btts_ensemble.probability)
                btts_pred = Prediction(
                    prediction_id=f"{fixture.canonical_id}_btts",
                    fixture_id=fixture.canonical_id,
                    market=Market.BTTS,
                    selection=btts_ensemble.selection,
                    probability=btts_ensemble.probability,
                    calibrated_probability=btts_ensemble.probability,
                    fair_odds=btts_fair,
                    confidence=confidence,
                    data_quality=data_quality,
                    data_freshness_score=int(data_freshness),
                )
                predictions.append(btts_pred)

            # Over 2.5 goals
            over_ensemble = self.prediction_engine.predict_goals_over(features, threshold=2.5)
            if over_ensemble.probability > 0.4:
                over_fair = probability_to_odds(over_ensemble.probability)
                over_pred = Prediction(
                    prediction_id=f"{fixture.canonical_id}_over_2_5",
                    fixture_id=fixture.canonical_id,
                    market=Market.OVER_GOALS,
                    selection=over_ensemble.selection,
                    probability=over_ensemble.probability,
                    calibrated_probability=over_ensemble.probability,
                    fair_odds=over_fair,
                    confidence=confidence,
                    data_quality=data_quality,
                    data_freshness_score=int(data_freshness),
                )
                predictions.append(over_pred)

        return predictions

    def _build_features_for_fixture(
        self,
        fixture: CanonicalFixture
    ) -> MatchFeatures:
        """Build MatchFeatures from a canonical fixture."""
        # In production, this would query historical data from the database
        # For now, use baseline defaults

        # Try to derive a default league tier from competition
        league_tier = "tier_2"  # Default
        if fixture.competition_name:
            comp_name = fixture.competition_name.lower()
            if any(x in comp_name for x in ["premier league", "la liga", "bundesliga", "serie a", "ligue 1"]):
                league_tier = "tier_1"
            elif any(x in comp_name for x in ["eredivisie", "primeira", "championship"]):
                league_tier = "tier_2"
            elif any(x in comp_name for x in ["scottish", "belgian", "turkish"]):
                league_tier = "tier_3"
            else:
                league_tier = "tier_4"

        return MatchFeatures(
            fixture_id=fixture.canonical_id,
            home_team_id=fixture.home_team_id,
            away_team_id=fixture.away_team_id,
            home_elo=1500.0,
            away_elo=1500.0,
            elo_difference=0.0,
            home_form_points_last5=1.5,
            away_form_points_last5=1.5,
            home_goals_scored_avg5=1.3,
            away_goals_scored_avg5=1.2,
            home_goals_conceded_avg5=1.1,
            away_goals_conceded_avg5=1.2,
            home_btts_rate=0.55,
            away_btts_rate=0.55,
            home_clean_sheet_rate=0.35,
            away_clean_sheet_rate=0.30,
            home_failed_to_score_rate=0.25,
            away_failed_to_score_rate=0.30,
            league_avg_goals=2.6,
            league_tier=league_tier,
            home_sample_size=20,  # Default
            away_sample_size=20,
        )

    def _predictions_to_selections(
        self,
        predictions: List[Prediction]
    ) -> List[Selection]:
        """Convert predictions to LongBet selections."""
        selections = []

        for pred in predictions:
            if not pred.has_value and pred.market == Market.MATCH_WINNER:
                continue
            if pred.confidence in (ConfidenceLevel.VERY_LOW, ConfidenceLevel.LOW):
                continue
            if pred.data_quality in (DataQuality.INSUFFICIENT, DataQuality.D):
                continue

            # Map market to selection name
            selection_name_map = {
                Market.MATCH_WINNER: pred.selection,
                Market.BTTS: pred.selection,
                Market.OVER_GOALS: pred.selection,
            }

            selection = Selection(
                selection_id=pred.prediction_id,
                fixture_id=pred.fixture_id,
                home_team="",  # Would come from fixture
                away_team="",
                market=pred.market.value,
                selection=selection_name_map.get(pred.market, pred.selection),
                probability=pred.probability,
                fair_odds=pred.fair_odds,
                available_odds=pred.market_odds if pred.market_odds > 0 else pred.fair_odds,
                confidence=pred.confidence.value,
                data_quality=pred.data_quality.value,
                edge=pred.edge_percentage,
                expected_value=pred.expected_value,
                has_value=pred.has_value,
            )
            selections.append(selection)

        return selections

    async def generate_briefing(
        self,
        target_date: date
    ) -> Dict:
        """Generate daily intelligence briefing."""
        summary = await self.run(target_date, run_ai=False)

        # Top signals
        top_signals = sorted(
            [p for p in summary.predictions if p.has_value and p.confidence in (ConfidenceLevel.HIGH, ConfidenceLevel.VERY_HIGH)],
            key=lambda x: x.expected_value,
            reverse=True
        )[:10]

        briefing = {
            "date": target_date.isoformat(),
            "summary": summary.to_dict(),
            "top_signals": [
                {
                    "fixture_id": p.fixture_id,
                    "market": p.market.value,
                    "selection": p.selection,
                    "probability": round(p.probability * 100, 1),
                    "fair_odds": round(p.fair_odds, 2),
                    "edge": round(p.edge_percentage, 1),
                    "expected_value": round(p.expected_value, 3),
                    "confidence": p.confidence.value,
                    "data_quality": p.data_quality.value,
                }
                for p in top_signals
            ],
            "longbets": {
                slip_type: self.optimizer.slip_to_dict(slip)
                for slip_type, slip in summary.slips.items()
                if len(slip.selections) > 0
            } if summary.slips else {},
            "data_quality": {
                "high_quality": sum(1 for p in summary.predictions if p.data_quality in (DataQuality.A, DataQuality.A_PLUS)),
                "medium_quality": sum(1 for p in summary.predictions if p.data_quality == DataQuality.B),
                "low_quality": sum(1 for p in summary.predictions if p.data_quality in (DataQuality.C, DataQuality.D)),
            },
            "recommendations": self._generate_recommendations(summary),
        }

        return briefing

    def _generate_recommendations(self, summary: DailySummary) -> List[str]:
        """Generate actionable recommendations."""
        recommendations = []

        if summary.fixtures_discovered == 0:
            recommendations.append("No fixtures discovered. Check source configuration.")

        if summary.fixtures_insufficient_data > summary.fixtures_discovered * 0.5:
            recommendations.append(
                f"More than 50% of fixtures have insufficient data ({summary.fixtures_insufficient_data}). "
                "Consider PASS for these matches."
            )

        if summary.high_confidence_predictions == 0 and summary.predictions_generated > 0:
            recommendations.append(
                "No high confidence predictions today. Consider PASS for all selections."
            )

        if summary.longbets_generated > 0:
            recommendations.append(
                f"{summary.longbets_generated} LongBet combinations available - review correlation before use."
            )

        if summary.sources_failed:
            recommendations.append(
                f"Sources failed: {', '.join(summary.sources_failed)}. Enable additional sources."
            )

        return recommendations
