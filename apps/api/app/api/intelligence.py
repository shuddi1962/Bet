"""
Intelligence API

Exposes the full prediction pipeline, LongBet optimizer, and AI gateway
as HTTP endpoints. These are the "brain" of the platform.
"""
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Optional, List, Dict
from datetime import date, datetime
import logging

from app.config import settings
from services.prediction_engine import (
    DailyPipeline,
    DailySummary,
    probability_to_odds,
    calculate_ev,
    ConfidenceLevel,
    DataQuality,
)
from services.optimizer import LongBetOptimizer, Selection, SlipType
from services.ai_gateway import AIRouter

logger = logging.getLogger(__name__)
router = APIRouter()

# Singleton pipeline instance (re-initialized per request with current API keys)
def _get_pipeline() -> DailyPipeline:
    api_keys = {
        "FOOTBALL_DATA_ORG": settings.FOOTBALL_DATA_API_KEY,
    }
    return DailyPipeline(api_keys=api_keys)


# =============================================================================
# SCHEMAS
# =============================================================================


class PipelineRunRequest(BaseModel):
    target_date: Optional[date] = None
    generate_predictions: bool = True
    generate_longbets: bool = True
    run_ai: bool = False


class PipelineRunResponse(BaseModel):
    success: bool
    summary: Dict
    top_signals: List[Dict]
    longbets: Dict[str, Dict]


class AnalyzeRequest(BaseModel):
    fixture_id: str
    market: str = "1x2"
    include_ai: bool = False


class SlipRequest(BaseModel):
    target_date: Optional[date] = None
    slip_type: str = Field("all", description="safe, balanced, value, goals, all")
    min_probability: float = 0.55
    max_correlation: float = 0.40


class AIReviewRequest(BaseModel):
    fixture_id: str
    question: str = "Provide analysis of this match and explain the key signals."


# =============================================================================
# ENDPOINTS
# =============================================================================


@router.post("/pipeline/run", response_model=PipelineRunResponse)
async def run_pipeline(req: PipelineRunRequest):
    """
    Run the full daily intelligence pipeline.

    This orchestrates:
    1. Fixture discovery across sources
    2. Source reconciliation (identity engine)
    3. Feature engineering
    4. Model ensemble predictions
    5. Value/PASS assessment
    6. LongBet slip generation
    """
    try:
        pipeline = _get_pipeline()
        target = req.target_date or date.today()

        briefing = await pipeline.generate_briefing(target)

        return PipelineRunResponse(
            success=True,
            summary=briefing["summary"],
            top_signals=briefing.get("top_signals", []),
            longbets=briefing.get("longbets", {}),
        )
    except Exception as e:
        logger.error(f"Pipeline run failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/pipeline/status")
async def pipeline_status():
    """
    Status of the last pipeline run and system health.
    """
    try:
        pipeline = _get_pipeline()
        ai_router = AIRouter()
        health = await ai_router.get_health()
        usage = ai_router.get_usage()
        return {
            "success": True,
            "data": {
                "ai_providers": health,
                "ai_usage": usage,
                "system": "operational",
            }
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "system": "degraded",
        }


@router.get("/fixtures/today")
async def get_today_fixtures(target_date: Optional[date] = None):
    """
    Get canonical fixtures for a given date with reconciliation status.
    """
    try:
        pipeline = _get_pipeline()
        target = target_date or date.today()
        discovery = await pipeline.discovery_service.discover(target)
        return {
            "success": True,
            "date": target.isoformat(),
            "data": {
                "total": discovery.total_discovered,
                "confirmed": discovery.confirmed,
                "needs_review": discovery.needs_review,
                "unresolved": discovery.unresolved,
                "fixtures": [
                    {
                        "canonical_id": f.canonical_id,
                        "home_team": f.home_team_name,
                        "away_team": f.away_team_name,
                        "competition": f.competition_name,
                        "kickoff_utc": f.kickoff_utc.isoformat() if f.kickoff_utc else None,
                        "confidence": round(f.reconciliation_confidence, 3),
                        "source_count": len(f.sources),
                    }
                    for f in discovery.fixtures
                ]
            }
        }
    except Exception as e:
        logger.error(f"Fixture fetch failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/slips/generate")
async def generate_slips(req: SlipRequest):
    """
    Generate LongBet slips for the given date.

    Returns multiple slip types: SAFE, BALANCED, VALUE, GOALS, CORNERS, CARDS.
    """
    try:
        pipeline = _get_pipeline()
        target = req.target_date or date.today()

        # Run pipeline to get predictions
        summary = await pipeline.run(target, generate_longbets=False)
        selections = pipeline._predictions_to_selections(summary.predictions)

        if not selections:
            return {
                "success": True,
                "data": {
                    "slips": {},
                    "message": "No qualifying selections - PASS for today",
                }
            }

        # Generate requested slip types
        optimizer = LongBetOptimizer(
            min_probability=req.min_probability,
            max_correlation=req.max_correlation,
        )
        slips: Dict = {}
        if req.slip_type in ("safe", "all"):
            slips["safe"] = optimizer.slip_to_dict(optimizer.generate_safe_slip(selections))
        if req.slip_type in ("balanced", "all"):
            slips["balanced"] = optimizer.slip_to_dict(optimizer.generate_balanced_slip(selections))
        if req.slip_type in ("value", "all"):
            slips["value"] = optimizer.slip_to_dict(optimizer.generate_value_slip(selections))
        if req.slip_type in ("goals", "all"):
            slips["goals"] = optimizer.slip_to_dict(optimizer.generate_market_slip(selections, "over_goals"))
        if req.slip_type in ("corners", "all"):
            slips["corners"] = optimizer.slip_to_dict(optimizer.generate_market_slip(selections, "corners"))
        if req.slip_type in ("cards", "all"):
            slips["cards"] = optimizer.slip_to_dict(optimizer.generate_market_slip(selections, "cards"))

        # Filter empty slips
        slips = {k: v for k, v in slips.items() if v.get("selection_count", 0) > 0}

        return {
            "success": True,
            "data": {
                "date": target.isoformat(),
                "slips": slips,
                "total_selections": len(selections),
            }
        }
    except Exception as e:
        logger.error(f"Slip generation failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/analyze")
async def analyze_fixture(req: AnalyzeRequest):
    """
    Run analysis on a specific fixture and return a full breakdown.

    Useful for the dashboard "Match Detail" view.
    """
    try:
        pipeline = _get_pipeline()
        discovery = await pipeline.discovery_service.discover(date.today())
        fixture = next(
            (f for f in discovery.fixtures if f.canonical_id == req.fixture_id),
            None
        )
        if not fixture:
            raise HTTPException(status_code=404, detail="Fixture not found")

        features = pipeline._build_features_for_fixture(fixture)

        response = {
            "fixture": {
                "canonical_id": fixture.canonical_id,
                "home_team": fixture.home_team_name,
                "away_team": fixture.away_team_name,
                "competition": fixture.competition_name,
                "kickoff_utc": fixture.kickoff_utc.isoformat() if fixture.kickoff_utc else None,
                "reconciliation_confidence": round(fixture.reconciliation_confidence, 3),
            },
            "markets": {}
        }

        if req.market in ("1x2", "all"):
            ens = pipeline.prediction_engine.predict_1x2(features)
            response["markets"]["1x2"] = {
                "home_win": {
                    "probability": round(ens.probability, 4),
                    "fair_odds": round(ens.fair_odds, 2),
                },
                "models": [
                    {
                        "name": m.model_name,
                        "probability": round(m.probability, 4),
                    }
                    for m in ens.models
                ],
                "disagreement_detected": ens.disagreement_detected,
            }

        if req.market in ("btts", "all"):
            ens = pipeline.prediction_engine.predict_btts(features)
            response["markets"]["btts"] = {
                "yes_probability": round(ens.probability, 4),
                "no_probability": round(1 - ens.probability, 4),
                "selection": ens.selection,
                "fair_odds": round(ens.fair_odds, 2),
            }

        if req.market in ("over_under", "all"):
            response["markets"]["over_under"] = {}
            for t in [1.5, 2.5, 3.5]:
                ens = pipeline.prediction_engine.predict_goals_over(features, threshold=t)
                response["markets"]["over_under"][f"over_{t}"] = {
                    "probability": round(ens.probability, 4),
                    "selection": ens.selection,
                    "fair_odds": round(ens.fair_odds, 2),
                }

        if req.include_ai:
            ai = AIRouter()
            context = {
                "features": {
                    "home_elo": features.home_elo,
                    "away_elo": features.away_elo,
                    "league_tier": features.league_tier,
                    "league_avg_goals": features.league_avg_goals,
                },
                "predictions": response["markets"],
            }
            ai_response = await ai.analyze(req.question, context)
            response["ai_explanation"] = {
                "provider": ai_response.provider,
                "content": ai_response.content,
            }

        return {"success": True, "data": response}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Analysis failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/ai/review")
async def ai_review(req: AIReviewRequest):
    """
    Ask the AI gateway a question about a specific fixture.
    """
    try:
        ai = AIRouter()
        pipeline = _get_pipeline()

        discovery = await pipeline.discovery_service.discover(date.today())
        fixture = next(
            (f for f in discovery.fixtures if f.canonical_id == req.fixture_id),
            None
        )
        if not fixture:
            raise HTTPException(status_code=404, detail="Fixture not found")

        features = pipeline._build_features_for_fixture(fixture)
        ens = pipeline.prediction_engine.predict_1x2(features)

        context = {
            "fixture": {
                "home": fixture.home_team_name,
                "away": fixture.away_team_name,
                "competition": fixture.competition_name,
            },
            "predictions": {
                "home_win_probability": round(ens.probability, 4),
                "models": [m.model_name for m in ens.models],
            },
            "features": {
                "league_tier": features.league_tier,
                "league_avg_goals": features.league_avg_goals,
            },
        }
        response = await ai.analyze(req.question, context)
        return {
            "success": True,
            "data": {
                "provider": response.provider,
                "content": response.content,
                "tokens_used": response.tokens_used,
                "latency_ms": response.latency_ms,
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"AI review failed: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/models")
async def list_models():
    """
    List registered ML models and their statuses.
    """
    from services.prediction_engine import ModelRegistry
    registry = ModelRegistry()
    # Pre-register baseline models
    registry.register("elo_v1", "1.0.0", "elo", {"k_factor": 20})
    registry.register("poisson_v1", "1.0.0", "poisson", {"max_goals": 6})
    registry.register("dixon_coles_v1", "1.0.0", "dixon_coles", {"rho": -0.15})
    return {
        "success": True,
        "data": {
            "models": registry.list_models(),
            "champion": registry.get_champion().__dict__ if registry.get_champion() else None,
        }
    }


@router.get("/health/intelligence")
async def intelligence_health():
    """
    Health check for the intelligence layer.
    """
    try:
        ai = AIRouter()
        providers_health = await ai.get_health()
        return {
            "success": True,
            "data": {
                "ai_providers": providers_health,
                "prediction_engine": "ready",
                "optimizer": "ready",
                "freshness_engine": "ready",
            }
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
        }
