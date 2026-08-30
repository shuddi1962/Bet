"""
Matches API
"""
from fastapi import APIRouter, Depends, Path
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from app.database import get_db
from app.models.fixture import Fixture
from app.models.match import MatchResult
from pydantic import BaseModel
from typing import Optional

router = APIRouter()


class MatchStatsResponse(BaseModel):
    home_goals: Optional[int]
    away_goals: Optional[int]
    home_xg: Optional[float]
    away_xg: Optional[float]
    home_shots: Optional[int]
    away_shots: Optional[int]
    home_shots_on_target: Optional[int]
    away_shots_on_target: Optional[int]
    home_corners: Optional[int]
    away_corners: Optional[int]
    home_cards: Optional[int]
    away_cards: Optional[int]
    home_fouls: Optional[int]
    away_fouls: Optional[int]
    home_possession: Optional[float]
    away_possession: Optional[float]
    referee: Optional[str]


@router.get("/{match_id}/stats")
async def get_match_stats(
    match_id: int = Path(..., gt=0),
    db: AsyncSession = Depends(get_db)
):
    query = select(MatchResult).where(MatchResult.fixture_id == match_id)
    result = await db.execute(query)
    match_result = result.scalar_one_or_none()

    if not match_result:
        return {
            "success": True,
            "data": None,
            "message": "Match result not yet available"
        }

    return {
        "success": True,
        "data": MatchStatsResponse.model_validate(match_result)
    }
