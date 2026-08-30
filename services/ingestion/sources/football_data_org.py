"""
Football-Data.org API Source - Active fixture source implementation
"""
from typing import List, Optional
import httpx
from datetime import date
from services.fixture_resolver import SourceFixture
import logging

logger = logging.getLogger(__name__)


class FootballDataOrgSource:
    """
    Fetches fixtures from football-data.org API.

    Requires free API key (https://www.football-data.org/)
    Free tier covers 12 competitions.
    """

    BASE_URL = "https://api.football-data.io/v4"
    COMPETITIONS = {
        "PL": "Premier League",
        "CL": "UEFA Champions League",
        "BL1": "Bundesliga",
        "SA": "Serie A",
        "FL1": "Ligue 1",
        "PD": "La Liga",
        "EC": "Championship",
        "PPL": "Primeira Liga",
        "BRA": "Brazilian Serie A",
        "MLS": "MLS",
        "ARC": "Argentine Primera",
        "ZPA": "Saudi Pro League",
    }

    def __init__(self, api_key: str, rate_limit_rpm: int = 10):
        self.api_key = api_key
        self.rate_limit_rpm = rate_limit_rpm
        self._client: Optional[httpx.AsyncClient] = None

    async def __aenter__(self):
        self._client = httpx.AsyncClient(
            timeout=30.0,
            headers={"X-Auth-Token": self.api_key}
        )
        return self

    async def __aexit__(self, *args):
        if self._client:
            await self._client.aclose()

    async def fetch_fixtures(self, target_date: date) -> List[SourceFixture]:
        """Fetch all fixtures for a specific date."""
        fixtures = []

        for comp_code, comp_name in self.COMPETITIONS.items():
            try:
                comp_fixtures = await self._fetch_competition_fixtures(comp_code, comp_name, target_date)
                fixtures.extend(comp_fixtures)
                # Respect rate limit
                await self._sleep(60 / self.rate_limit_rpm)
            except Exception as e:
                logger.warning(f"Failed to fetch {comp_code}: {e}")

        return fixtures

    async def _fetch_competition_fixtures(
        self,
        competition_code: str,
        competition_name: str,
        target_date: date
    ) -> List[SourceFixture]:
        """Fetch fixtures for one competition."""
        if not self._client:
            return []

        url = f"{self.BASE_URL}/competitions/{competition_code}/matches"
        params = {
            "dateFrom": target_date.isoformat(),
            "dateTo": target_date.isoformat(),
            "matchday": "NEXT_25",  # Covers upcoming matches
        }

        try:
            response = await self._client.get(url, params=params)
            if response.status_code == 429:
                logger.warning(f"Rate limited for {competition_code}")
                return []

            if response.status_code != 200:
                logger.warning(f"API error for {competition_code}: {response.status_code}")
                return []

            data = response.json()
            matches = data.get("matches", [])
            fixtures = []

            for match in matches:
                utc_date = match.get("utcDate", "")
                date_part = utc_date.split("T")[0] if utc_date else target_date.isoformat()
                time_part = utc_date.split("T")[1][:5] if "T" in utc_date else ""

                home_team = match.get("homeTeam", {}) or {}
                away_team = match.get("awayTeam", {}) or {}

                fixture = SourceFixture(
                    source_name="football-data.org",
                    source_id="football-data.org",
                    external_id=str(match.get("id", "")),
                    external_url=f"https://www.football-data.org/competition/{competition_code}",
                    home_team_name=home_team.get("name", ""),
                    away_team_name=away_team.get("name", ""),
                    kickoff_date=date_part,
                    kickoff_time=time_part,
                    competition_name=competition_name,
                    round=str(match.get("matchday", "")),
                    venue=None,
                )
                fixtures.append(fixture)

            return fixtures

        except Exception as e:
            logger.error(f"Error fetching {competition_code}: {e}")
            return []

    async def _sleep(self, seconds: float):
        """Simple rate limit sleep."""
        import asyncio
        await asyncio.sleep(seconds)
