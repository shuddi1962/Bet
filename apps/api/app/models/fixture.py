"""
Fixture Models
"""
from datetime import datetime
from sqlalchemy import String, Integer, Boolean, ForeignKey, DateTime, Float, Enum, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import BaseModel
import enum


class FixtureStatus(enum.Enum):
    DISCOVERED = "discovered"
    CONFIRMED = "confirmed"
    DATA_COLLECTION = "data_collection"
    PREMATCH = "prematch"
    LINEUP_PENDING = "lineup_pending"
    FINAL_PREMATCH = "final_prematch"
    LIVE = "live"
    FINISHED = "finished"
    SETTLED = "settled"
    EVALUATED = "evaluated"
    POSTPONED = "postponed"
    CANCELLED = "cancelled"
    ABANDONED = "abandoned"
    SUSPENDED = "suspended"


class Fixture(BaseModel):
    __tablename__ = "fixtures"

    competition_id: Mapped[int] = mapped_column(ForeignKey("competitions.id", ondelete="SET NULL"), nullable=False)
    season_id: Mapped[int | None] = mapped_column(ForeignKey("seasons.id", ondelete="SET NULL"))
    home_team_id: Mapped[int] = mapped_column(ForeignKey("teams.id", ondelete="CASCADE"), nullable=False)
    away_team_id: Mapped[int] = mapped_column(ForeignKey("teams.id", ondelete="CASCADE"), nullable=False)

    scheduled_kickoff_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    venue_id: Mapped[int | None] = mapped_column(Integer)
    status: Mapped[FixtureStatus] = mapped_column(Enum(FixtureStatus), default=FixtureStatus.DISCOVERED)
    matchday: Mapped[int | None] = mapped_column(Integer)
    round: Mapped[str | None] = mapped_column(String(100))
    stage: Mapped[str | None] = mapped_column(String(100))
    source_confidence: Mapped[float] = mapped_column(Float, default=1.0)
    needs_review: Mapped[bool] = mapped_column(Boolean, default=False)
    review_notes: Mapped[str | None] = mapped_column(Text)

    competition: Mapped["Competition"] = relationship("Competition", back_populates="fixtures")
    season: Mapped["Season"] = relationship("Season", back_populates="fixtures")
    home_team: Mapped["Team"] = relationship("Team", back_populates="home_fixtures", foreign_keys=[home_team_id])
    away_team: Mapped["Team"] = relationship("Team", back_populates="away_fixtures", foreign_keys=[away_team_id])
    sources: Mapped[list["FixtureSource"]] = relationship(
        "FixtureSource", back_populates="fixture", cascade="all, delete-orphan"
    )
    match_result: Mapped["MatchResult"] = relationship(
        "MatchResult", back_populates="fixture", uselist=False, cascade="all, delete-orphan"
    )
    predictions: Mapped[list["Prediction"]] = relationship(
        "Prediction", back_populates="fixture", cascade="all, delete-orphan"
    )


class FixtureSource(BaseModel):
    __tablename__ = "fixture_sources"

    fixture_id: Mapped[int] = mapped_column(ForeignKey("fixtures.id", ondelete="CASCADE"), nullable=False)
    source_id: Mapped[int] = mapped_column(ForeignKey("data_sources.id", ondelete="CASCADE"), nullable=False)
    external_id: Mapped[str] = mapped_column(String(200), nullable=False)
    external_url: Mapped[str | None] = mapped_column(String(500))
    data_payload: Mapped[str | None] = mapped_column(Text)
    last_verified: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    fixture: Mapped["Fixture"] = relationship("Fixture", back_populates="sources")
    source: Mapped["DataSource"] = relationship("DataSource", back_populates="fixture_sources")
