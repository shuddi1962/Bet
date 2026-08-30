"""
Team Models
"""
from sqlalchemy import String, Integer, Boolean, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import BaseModel


class Team(BaseModel):
    __tablename__ = "teams"

    canonical_name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    short_name: Mapped[str] = mapped_column(String(50), nullable=False)
    country: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    city: Mapped[str | None] = mapped_column(String(100))
    logo_url: Mapped[str | None] = mapped_column(String(500))
    founded_year: Mapped[int | None] = mapped_column(Integer)
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    aliases: Mapped[list["TeamAlias"]] = relationship(
        "TeamAlias", back_populates="team", cascade="all, delete-orphan"
    )

    home_fixtures: Mapped[list["Fixture"]] = relationship(
        "Fixture", back_populates="home_team", foreign_keys="Fixture.home_team_id"
    )
    away_fixtures: Mapped[list["Fixture"]] = relationship(
        "Fixture", back_populates="away_team", foreign_keys="Fixture.away_team_id"
    )


class TeamAlias(BaseModel):
    __tablename__ = "team_aliases"

    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id", ondelete="CASCADE"), nullable=False)
    alias: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    source_id: Mapped[int | None] = mapped_column(ForeignKey("data_sources.id"))

    team: Mapped["Team"] = relationship("Team", back_populates="aliases")
