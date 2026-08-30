"""
Predictions API
"""
from fastapi import APIRouter, Query, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from app.database import get_db
from app.models.prediction import Prediction, MarketType, ConfidenceLevel
from app.models.fixture import Fixture
from pydantic import BaseModel
from typing import Optional

router = APIRouter()


class PredictionResponse(BaseModel):
    id: int
    market: str
    selection: str
    raw_probability: float
    calibrated_probability: float
    fair_odds: float
    confidence: str
    data_quality: str
    model_version: str
    created_at: str

    class Config:
        from_attributes = True


class PredictionWithFixture(BaseModel):
    prediction: PredictionResponse
    fixture_id: int
    home_team: str
    away_team: str
    competition: str
    scheduled_kickoff_utc: str


@router.get("/")
async def get_predictions(
    fixture_id: Optional[int] = Query(None),
    market: Optional[str] = Query(None),
    confidence: Optional[str] = Query(None),
    limit: int = Query(50, le=200),
    db: AsyncSession = Depends(get_db)
):
    query = select(Prediction)

    if fixture_id:
        query = query.where(Prediction.fixture_id == fixture_id)
    if market:
        try:
            market_enum = MarketType(market)
            query = query.where(Prediction.market == market_enum)
        except ValueError:
            pass
    if confidence:
        try:
            confidence_enum = ConfidenceLevel(confidence)
            query = query.where(Prediction.confidence == confidence_enum)
        except ValueError:
            pass

    query = query.order_by(Prediction.calibrated_probability.desc()).limit(limit)
    result = await db.execute(query)
    predictions = result.scalars().all()

    return {
        "success": True,
        "data": [PredictionResponse.model_validate(p) for p in predictions],
        "meta": {"count": len(predictions)}
    }


@router.get("/top")
async def get_top_predictions(
    min_probability: float = Query(0.60, ge=0, le=1),
    market: Optional[str] = Query(None),
    limit: int = Query(20, le=50),
    db: AsyncSession = Depends(get_db)
):
    query = select(Prediction).options(
        selectinload(Prediction.fixture).selectinload(Fixture.home_team),
        selectinload(Prediction.fixture).selectinload(Fixture.away_team),
        selectinload(Prediction.fixture).selectinload(Fixture.competition)
    ).where(Prediction.calibrated_probability >= min_probability)

    if market:
        try:
            market_enum = MarketType(market)
            query = query.where(Prediction.market == market_enum)
        except ValueError:
            pass

    query = query.order_by(Prediction.calibrated_probability.desc()).limit(limit)
    result = await db.execute(query)
    predictions = result.scalars().all()

    data = []
    for p in predictions:
        f = p.fixture
        data.append({
            "id": p.id,
            "fixture_id": f.id,
            "home_team": f.home_team.canonical_name,
            "away_team": f.away_team.canonical_name,
            "competition": f.competition.name,
            "scheduled_kickoff_utc": f.scheduled_kickoff_utc.isoformat(),
            "market": p.market.value,
            "selection": p.selection,
            "probability": round(p.calibrated_probability * 100, 1),
            "fair_odds": round(p.fair_odds, 2),
            "confidence": p.confidence.value,
            "data_quality": p.data_quality.value
        })

    return {
        "success": True,
        "data": data,
        "meta": {"count": len(data)}
    }
