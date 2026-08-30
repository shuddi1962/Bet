"""
Fixtures API
"""
from fastapi import APIRouter, Query, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from sqlalchemy.orm import selectinload
from datetime import datetime, date
from typing import Optional
from app.database import get_db
from app.models.fixture import Fixture, FixtureStatus
from app.models.team import Team
from app.models.competition import Competition
from pydantic import BaseModel

router = APIRouter()


class TeamInfo(BaseModel):
    id: int
    name: str
    short_name: str
    country: str

    class Config:
        from_attributes = True


class CompetitionInfo(BaseModel):
    id: int
    name: str
    short_name: str
    country: str

    class Config:
        from_attributes = True


class FixtureResponse(BaseModel):
    id: int
    home_team: TeamInfo
    away_team: TeamInfo
    competition: CompetitionInfo
    scheduled_kickoff_utc: datetime
    status: str
    matchday: Optional[int]
    round: Optional[str]
    source_confidence: float
    needs_review: bool

    class Config:
        from_attributes = True


class FixturesListResponse(BaseModel):
    success: bool = True
    data: list[FixtureResponse]
    meta: dict


@router.get("/", response_model=FixturesListResponse)
async def get_fixtures(
    date_filter: Optional[date] = Query(None, description="Filter fixtures by date (YYYY-MM-DD)"),
    competition_id: Optional[int] = Query(None, description="Filter by competition ID"),
    status: Optional[str] = Query(None, description="Filter by status"),
    limit: int = Query(100, le=500),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db)
):
    query = select(Fixture).options(
        selectinload(Fixture.home_team),
        selectinload(Fixture.away_team),
        selectinload(Fixture.competition)
    )

    conditions = []
    if date_filter:
        start_of_day = datetime.combine(date_filter, datetime.min.time())
        end_of_day = datetime.combine(date_filter, datetime.max.time())
        conditions.append(Fixture.scheduled_kickoff_utc.between(start_of_day, end_of_day))

    if competition_id:
        conditions.append(Fixture.competition_id == competition_id)

    if status:
        try:
            status_enum = FixtureStatus(status)
            conditions.append(Fixture.status == status_enum)
        except ValueError:
            pass

    if conditions:
        query = query.where(and_(*conditions))

    query = query.order_by(Fixture.scheduled_kickoff_utc).limit(limit).offset(offset)
    result = await db.execute(query)
    fixtures = result.scalars().all()

    fixture_responses = [
        FixtureResponse(
            id=f.id,
            home_team=TeamInfo(
                id=f.home_team.id,
                name=f.home_team.canonical_name,
                short_name=f.home_team.short_name,
                country=f.home_team.country
            ),
            away_team=TeamInfo(
                id=f.away_team.id,
                name=f.away_team.canonical_name,
                short_name=f.away_team.short_name,
                country=f.away_team.country
            ),
            competition=CompetitionInfo(
                id=f.competition.id,
                name=f.competition.name,
                short_name=f.competition.short_name,
                country=f.competition.country
            ),
            scheduled_kickoff_utc=f.scheduled_kickoff_utc,
            status=f.status.value,
            matchday=f.matchday,
            round=f.round,
            source_confidence=f.source_confidence,
            needs_review=f.needs_review
        )
        for f in fixtures
    ]

    return FixturesListResponse(
        data=fixture_responses,
        meta={
            "timestamp": datetime.utcnow().isoformat(),
            "version": "1.0.0",
            "count": len(fixture_responses)
        }
    )


@router.get("/{fixture_id}", response_model=dict)
async def get_fixture(fixture_id: int, db: AsyncSession = Depends(get_db)):
    query = select(Fixture).options(
        selectinload(Fixture.home_team),
        selectinload(Fixture.away_team),
        selectinload(Fixture.competition),
        selectinload(Fixture.sources),
        selectinload(Fixture.match_result)
    ).where(Fixture.id == fixture_id)

    result = await db.execute(query)
    fixture = result.scalar_one_or_none()

    if not fixture:
        raise HTTPException(status_code=404, detail="Fixture not found")

    return {
        "success": True,
        "data": {
            "id": fixture.id,
            "home_team": {
                "id": fixture.home_team.id,
                "name": fixture.home_team.canonical_name,
                "short_name": fixture.home_team.short_name
            },
            "away_team": {
                "id": fixture.away_team.id,
                "name": fixture.away_team.canonical_name,
                "short_name": fixture.away_team.short_name
            },
            "competition": {
                "id": fixture.competition.id,
                "name": fixture.competition.name,
                "country": fixture.competition.country
            },
            "scheduled_kickoff_utc": fixture.scheduled_kickoff_utc.isoformat(),
            "status": fixture.status.value,
            "source_confidence": fixture.source_confidence,
            "sources_count": len(fixture.sources)
        },
        "meta": {"timestamp": datetime.utcnow().isoformat()}
    }
