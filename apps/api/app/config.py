"""
Configuration Management - Environment Variables
"""
from pydantic_settings import BaseSettings
from functools import lru_cache
from typing import Optional


class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/football_intelligence"
    DATABASE_URL_SYNC: str = "postgresql://postgres:postgres@localhost:5432/football_intelligence"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    REDIS_PASSWORD: Optional[str] = None

    # Application
    APP_ENV: str = "development"
    DEBUG: bool = True
    LOG_LEVEL: str = "INFO"

    # API Keys
    FOOTBALL_DATA_API_KEY: str = ""
    ODDS_API_KEY: str = ""
    OPENCODE_API_KEY: str = ""
    ALL_SPORTS_API_KEY: str = ""

    # Data Sources
    DATA_SOURCE_FOOTBALL_DATA_ENABLED: bool = True
    DATA_SOURCE_ODDS_API_ENABLED: bool = False
    DATA_SOURCE_ESPN_ENABLED: bool = False

    # Cache TTL
    CACHE_TTL_FIXTURES: int = 300
    CACHE_TTL_TEAMS: int = 3600
    CACHE_TTL_LEAGUES: int = 3600
    CACHE_TTL_HISTORICAL: int = 86400

    # Prediction Settings
    MIN_CONFIDENCE_THRESHOLD: float = 0.60
    MIN_DATA_QUALITY_THRESHOLD: str = "C"

    # LongBet Settings
    LONGBET_MAX_SELECTIONS: int = 10
    LONGBET_MAX_CORRELATION: float = 0.5
    LONGBET_MIN_PROBABILITY: float = 0.50

    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
