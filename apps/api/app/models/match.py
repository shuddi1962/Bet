"""
Match Result and Event Models
"""
from sqlalchemy import String, Integer, Float, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import BaseModel


class MatchResult(BaseModel):
    __tablename__ = "match_results"

    fixture_id: Mapped[int] = mapped_column(ForeignKey("fixtures.id", ondelete="CASCADE"), nullable=False, unique=True)

    home_goals: Mapped[int | None] = mapped_column(Integer)
    away_goals: Mapped[int | None] = mapped_column(Integer)
    home_xg: Mapped[float | None] = mapped_column(Float)
    away_xg: Mapped[float | None] = mapped_column(Float)

    home_shots: Mapped[int | None] = mapped_column(Integer)
    away_shots: Mapped[int | None] = mapped_column(Integer)
    home_shots_on_target: Mapped[int | None] = mapped_column(Integer)
    away_shots_on_target: Mapped[int | None] = mapped_column(Integer)

    home_corners: Mapped[int | None] = mapped_column(Integer)
    away_corners: Mapped[int | None] = mapped_column(Integer)
    home_cards: Mapped[int | None] = mapped_column(Integer)
    away_cards: Mapped[int | None] = mapped_column(Integer)
    home_fouls: Mapped[int | None] = mapped_column(Integer)
    away_fouls: Mapped[int | None] = mapped_column(Integer)

    home_possession: Mapped[float | None] = mapped_column(Float)
    away_possession: Mapped[float | None] = mapped_column(Float)

    referee: Mapped[str | None] = mapped_column(String(200))

    fixture: Mapped["Fixture"] = relationship("Fixture", back_populates="match_result")
    events: Mapped[list["MatchEvent"]] = relationship(
        "MatchEvent", back_populates="match_result", cascade="all, delete-orphan"
    )


class MatchEvent(BaseModel):
    __tablename__ = "match_events"

    match_result_id: Mapped[int] = mapped_column(ForeignKey("match_results.id", ondelete="CASCADE"), nullable=False)
    event_type: Mapped[str] = mapped_column(String(50), nullable=False)
    minute: Mapped[int | None] = mapped_column(Integer)
    player: Mapped[str | None] = mapped_column(String(200))
    team: Mapped[str | None] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(Text)

    match_result: Mapped["MatchResult"] = relationship("MatchResult", back_populates="events")
