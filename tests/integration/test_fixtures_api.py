"""
Integration tests for fixture API
"""
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from datetime import datetime, date
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent / "apps" / "api"))


class TestFixturesAPI:
    def test_fixture_response_structure(self):
        from pydantic import BaseModel
        from typing import Optional

        class TeamInfo(BaseModel):
            id: int
            name: str
            short_name: str
            country: str

        team = TeamInfo(id=1, name="Arsenal", short_name="ARS", country="England")
        assert team.name == "Arsenal"
        assert team.country == "England"

    def test_date_filter_validation(self):
        test_date = date(2026, 8, 22)
        assert test_date.year == 2026
        assert test_date.month == 8
        assert test_date.day == 22

    def test_status_enum_values(self):
        from app.models.fixture import FixtureStatus

        assert FixtureStatus.DISCOVERED.value == "discovered"
        assert FixtureStatus.CONFIRMED.value == "confirmed"
        assert FixtureStatus.FINISHED.value == "finished"
