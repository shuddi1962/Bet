"""
Leagues/Competitions API
"""
from fastapi import APIRouter, Query, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models.competition import Competition, CompetitionTier
from pydantic import BaseModel
from typing import Optional

router = APIRouter()


class CompetitionResponse(BaseModel):
    id: int
    name: str
    short_name: str
    country: str
    tier: str
    competition_type: str
    logo_url: Optional[str]
    active: bool

    class Config:
        from_attributes = True


@router.get("/")
async def get_competitions(
    country: Optional[str] = Query(None),
    tier: Optional[str] = Query(None),
    active: bool = Query(True),
    limit: int = Query(100, le=500),
    db: AsyncSession = Depends(get_db)
):
    query = select(Competition)

    if country:
        query = query.where(Competition.country == country)
    if tier:
        try:
            tier_enum = CompetitionTier(tier)
            query = query.where(Competition.tier == tier_enum)
        except ValueError:
            pass
    query = query.where(Competition.active == active)
    query = query.order_by(Competition.country, Competition.name)

    result = await db.execute(query)
    competitions = result.scalars().all()

    return {
        "success": True,
        "data": [CompetitionResponse.model_validate(c) for c in competitions],
        "meta": {"count": len(competitions)}
    }


@router.get("/{competition_id}")
async def get_competition(competition_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Competition).where(Competition.id == competition_id))
    competition = result.scalar_one_or_none()

    if not competition:
        raise HTTPException(status_code=404, detail="Competition not found")

    return {
        "success": True,
        "data": CompetitionResponse.model_validate(competition)
    }
