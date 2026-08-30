"""
Ingestion Services Package
"""
from services.ingestion.base import DataCollector, CollectorResponse
from services.ingestion.football_data_uk import FootballDataUKCollector

__all__ = [
    "DataCollector",
    "CollectorResponse",
    "FootballDataUKCollector",
]
