"""
Data Source Registry Model
"""
from sqlalchemy import String, Integer, Boolean, DateTime, Text, Enum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime
from app.models.base import BaseModel
import enum


class AccessType(enum.Enum):
    OPEN_DATASET = "open_dataset"
    PUBLIC_API = "public_api"
    FREE_API = "free_api"
    PAID_API = "paid_api"
    LICENSED_FEED = "licensed_feed"
    PERMITTED_WEB = "permitted_web"
    RESTRICTED_WEB = "restricted_web"
    UNKNOWN = "unknown"


class LicenseStatus(enum.Enum):
    OPEN = "open"
    CC0 = "cc0"
    CC_BY = "cc_by"
    RESEARCH_ONLY = "research_only"
    PERSONAL_USE = "personal_use"
    COMMERCIAL_ALLOWED = "commercial_allowed"
    REQUIRES_LICENSE = "requires_license"
    UNKNOWN = "unknown"


class AutomationStatus(enum.Enum):
    ENABLED = "enabled"
    DISABLED = "disabled"
    READY = "ready"
    BLOCKED = "blocked"
    NOT_TESTED = "not_tested"


class DataSource(BaseModel):
    __tablename__ = "data_sources"

    name: Mapped[str] = mapped_column(String(200), nullable=False, unique=True)
    type: Mapped[str] = mapped_column(String(50), nullable=False)
    base_url: Mapped[str | None] = mapped_column(String(500))
    access_type: Mapped[AccessType] = mapped_column(Enum(AccessType), default=AccessType.UNKNOWN)
    license_status: Mapped[LicenseStatus] = mapped_column(Enum(LicenseStatus), default=LicenseStatus.UNKNOWN)
    automation_status: Mapped[AutomationStatus] = mapped_column(Enum(AutomationStatus), default=AutomationStatus.NOT_TESTED)

    rate_limit: Mapped[str | None] = mapped_column(String(100))
    coverage: Mapped[str | None] = mapped_column(Text)
    historical_coverage: Mapped[str | None] = mapped_column(Text)
    commercial_use: Mapped[bool] = mapped_column(Boolean, default=False)
    redistribution_allowed: Mapped[bool] = mapped_column(Boolean, default=False)

    enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    priority: Mapped[int] = mapped_column(Integer, default=100)

    last_success: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_failure: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    notes: Mapped[str | None] = mapped_column(Text)

    fixture_sources: Mapped[list["FixtureSource"]] = relationship(
        "FixtureSource", back_populates="source"
    )
    team_aliases: Mapped[list["TeamAlias"]] = relationship("TeamAlias")
    competition_aliases: Mapped[list["CompetitionAlias"]] = relationship("CompetitionAlias")
