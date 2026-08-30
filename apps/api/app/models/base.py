"""
Base Model with Common Fields
"""
from datetime import datetime
from sqlalchemy import DateTime, Boolean
from sqlalchemy.orm import Mapped, mapped_column, declared_attr
from app.database import Base


class BaseModel(Base):
    __abstract__ = True

    @declared_attr
    def created_at(cls) -> Mapped[datetime]:
        return mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    @declared_attr
    def updated_at(cls) -> Mapped[datetime]:
        return mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
