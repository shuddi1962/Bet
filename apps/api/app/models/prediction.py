"""
Prediction Models
"""
from datetime import datetime
from sqlalchemy import String, Integer, Float, Boolean, ForeignKey, DateTime, Text, Enum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import BaseModel
import enum


class MarketType(enum.Enum):
    MATCH_WINNER = "match_winner"
    DRAW_NO_BET = "draw_no_bet"
    BTTS = "btts"
    OVER_GOALS = "over_goals"
    UNDER_GOALS = "under_goals"
    ASIAN_HANDICAP = "asian_handicap"
    CORNERS = "corners"
    CARDS = "cards"
    SHOTS = "shots"
    SHOTS_ON_TARGET = "shots_on_target"
    FOULS = "fouls"
    CORRECT_SCORE = "correct_score"


class ConfidenceLevel(enum.Enum):
    VERY_LOW = "very_low"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    VERY_HIGH = "very_high"


class DataQuality(enum.Enum):
    INSUFFICIENT = "insufficient"
    D = "d"
    C = "c"
    B = "b"
    A = "a"
    A_PLUS = "a_plus"


class Prediction(BaseModel):
    __tablename__ = "predictions"

    fixture_id: Mapped[int] = mapped_column(ForeignKey("fixtures.id", ondelete="CASCADE"), nullable=False)
    market: Mapped[MarketType] = mapped_column(Enum(MarketType), nullable=False)
    selection: Mapped[str] = mapped_column(String(200), nullable=False)
    raw_probability: Mapped[float] = mapped_column(Float, nullable=False)
    calibrated_probability: Mapped[float] = mapped_column(Float, nullable=False)
    fair_odds: Mapped[float] = mapped_column(Float, nullable=False)

    confidence: Mapped[ConfidenceLevel] = mapped_column(Enum(ConfidenceLevel))
    data_quality: Mapped[DataQuality] = mapped_column(Enum(DataQuality))

    model_version: Mapped[str] = mapped_column(String(50), default="1.0.0")
    feature_version: Mapped[str] = mapped_column(String(50), default="1.0.0")

    source_id: Mapped[int | None] = mapped_column(ForeignKey("data_sources.id"))

    fixture: Mapped["Fixture"] = relationship("Fixture", back_populates="predictions")
    locks: Mapped[list["PredictionLock"]] = relationship(
        "PredictionLock", back_populates="prediction", cascade="all, delete-orphan"
    )


class PredictionLock(BaseModel):
    __tablename__ = "prediction_locks"

    prediction_id: Mapped[int] = mapped_column(ForeignKey("predictions.id", ondelete="CASCADE"), nullable=False)
    locked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    locked_by: Mapped[str] = mapped_column(String(100), default="system")

    prediction: Mapped["Prediction"] = relationship("Prediction", back_populates="locks")
