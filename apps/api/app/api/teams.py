"""
Teams API
"""
from fastapi import APIRouter, Query, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import get_db
from app.models.team import Team
from pydantic import BaseModel
from typing import Optional

router = APIRouter()


class TeamResponse(BaseModel):
    id: int
    canonical_name: str
    short_name: str
    country: str
    city: Optional[str]
    logo_url: Optional[str]
    founded_year: Optional[int]
    active: bool

    class Config:
        from_attributes = True


@router.get("/")
async def get_teams(
    country: Optional[str] = Query(None),
    active: bool = Query(True),
    limit: int = Query(100, le=500),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db)
):
    query = select(Team)

    if country:
        query = query.where(Team.country == country)
    query = query.where(Team.active == active)
    query = query.order_by(Team.canonical_name).limit(limit).offset(offset)

    result = await db.execute(query)
    teams = result.scalars().all()

    return {
        "success": True,
        "data": [TeamResponse.model_validate(t) for t in teams],
        "meta": {"count": len(teams)}
    }


@router.get("/{team_id}")
async def get_team(team_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Team).where(Team.id == team_id))
    team = result.scalar_one_or_none()

    if not team:
        raise HTTPException(status_code=404, detail="Team not found")

    return {
        "success": True,
        "data": TeamResponse.model_validate(team)
    }
