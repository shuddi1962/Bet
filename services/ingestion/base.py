"""
Data Collector Interface
All collectors must implement this interface
"""
from abc import ABC, abstractmethod
from typing import Any, Optional, Dict
from dataclasses import dataclass
from datetime import datetime
import asyncio
import logging

logger = logging.getLogger(__name__)


@dataclass
class CollectorResponse:
    success: bool
    data: Optional[Any] = None
    error: Optional[str] = None
    source: str = ""
    timestamp: datetime = None
    retry_count: int = 0

    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.utcnow()


class DataCollector(ABC):
    source_name: str = "base"

    def __init__(
        self,
        max_retries: int = 3,
        timeout: int = 30,
        rate_limit_delay: float = 1.0,
    ):
        self.max_retries = max_retries
        self.timeout = timeout
        self.rate_limit_delay = rate_limit_delay
        self.logger = logging.getLogger(f"collector.{self.source_name}")

    @abstractmethod
    async def fetch(self, **kwargs) -> CollectorResponse:
        """Fetch data from source"""
        pass

    @abstractmethod
    def normalize(self, raw_data: Any) -> Dict[str, Any]:
        """Normalize raw data to standard format"""
        pass

    @abstractmethod
    def validate(self, data: Dict[str, Any]) -> bool:
        """Validate normalized data"""
        pass

    def store(self, data: Dict[str, Any]) -> bool:
        """Store data (implemented by subclasses)"""
        return True

    async def collect(self, **kwargs) -> CollectorResponse:
        """Main collection method with retries and rate limiting"""
        for attempt in range(self.max_retries):
            try:
                if attempt > 0:
                    await asyncio.sleep(self.rate_limit_delay * attempt)

                response = await self.fetch(**kwargs)

                if response.success:
                    normalized = self.normalize(response.data)
                    if self.validate(normalized):
                        self.store(normalized)
                        return response
                    else:
                        return CollectorResponse(
                            success=False,
                            error="Validation failed",
                            source=self.source_name,
                        )
                else:
                    if not self._should_retry(response.error):
                        return response

            except Exception as e:
                self.logger.error(f"Collection error: {e}", exc_info=True)
                if attempt == self.max_retries - 1:
                    return CollectorResponse(
                        success=False,
                        error=str(e),
                        source=self.source_name,
                        retry_count=attempt + 1,
                    )

        return CollectorResponse(
            success=False,
            error="Max retries exceeded",
            source=self.source_name,
            retry_count=self.max_retries,
        )

    def _should_retry(self, error: Optional[str]) -> bool:
        """Determine if error is retryable"""
        if not error:
            return False
        non_retryable = ["auth", "license", "not_found", "forbidden"]
        return not any(e in error.lower() for e in non_retryable)
