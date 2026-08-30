"""
Competition and Season Models
"""
from sqlalchemy import String, Integer, Boolean, ForeignKey, Enum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import BaseModel
import enum


class CompetitionTier(enum.Enum):
    TIER_1 = "tier_1"
    TIER_2 = "tier_2"
    TIER_3 = "tier_3"
    TIER_4 = "tier_4"


class CompetitionType(enum.Enum):
    LEAGUE = "league"
    CUP = "cup"
    INTERNATIONAL = "international"
    CLUB_FRIENDLY = "friendly"


class Competition(BaseModel):
    __tablename__ = "competitions"

    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    short_name: Mapped[str] = mapped_column(String(50), nullable=False)
    country: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    tier: Mapped[CompetitionTier] = mapped_column(Enum(CompetitionTier), default=CompetitionTier.TIER_3)
    competition_type: Mapped[CompetitionType] = mapped_column(Enum(CompetitionType), default=CompetitionType.LEAGUE)
    logo_url: Mapped[str | None] = mapped_column(String(500))
    external_api_id: Mapped[str | None] = mapped_column(String(200))
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    aliases: Mapped[list["CompetitionAlias"]] = relationship(
        "CompetitionAlias", back_populates="competition", cascade="all, delete-orphan"
    )
    seasons: Mapped[list["Season"]] = relationship(
        "Season", back_populates="competition", cascade="all, delete-orphan"
    )
    fixtures: Mapped[list["Fixture"]] = relationship("Fixture", back_populates="competition")


class CompetitionAlias(BaseModel):
    __tablename__ = "competition_aliases"

    competition_id: Mapped[int] = mapped_column(ForeignKey("competitions.id", ondelete="CASCADE"), nullable=False)
    alias: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    source_id: Mapped[int | None] = mapped_column(ForeignKey("data_sources.id"))

    competition: Mapped["Competition"] = relationship("Competition", back_populates="aliases")


class Season(BaseModel):
    __tablename__ = "seasons"

    competition_id: Mapped[int] = mapped_column(ForeignKey("competitions.id", ondelete="CASCADE"), nullable=False)
    year: Mapped[int] = mapped_column(Integer, nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    start_date: Mapped[str | None] = mapped_column(String(10))
    end_date: Mapped[str | None] = mapped_column(String(10))
    current: Mapped[bool] = mapped_column(Boolean, default=False)

    competition: Mapped["Competition"] = relationship("Competition", back_populates="seasons")
    fixtures: Mapped[list["Fixture"]] = relationship("Fixture", back_populates="season")
