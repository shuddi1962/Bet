"""
Real fixture fetchers for football-data.org API.
Free tier: 10 requests/minute. No API key required for limited competitions,
but with key we get all major European leagues.
"""
import asyncio
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime, date
import httpx

from services.fixture_resolver.fixture_matcher import SourceFixture

logger = logging.getLogger(__name__)

FOOTBALL_DATA_BASE = "https://api.football-data.org/v4"

COMPETITION_CODES = {
    "PL": "Premier League",
    "PD": "La Liga",
    "BL1": "Bundesliga",
    "SA": "Serie A",
    "FL1": "Ligue 1",
    "DED": "Eredivisie",
    "PPL": "Primeira Liga",
    "ELC": "Championship",
    "BSA": "Brasileirão",
    "CL": "Champions League",
    "EC": "Euro Championship",
    "WC": "World Cup",
}


class FootballDataOrgSource:
    """Real fetcher for football-data.org (free tier with API key)."""

    def __init__(self, api_key: Optional[str] = None, rate_limit: float = 6.5):
        self.api_key = api_key
        self.rate_limit = rate_limit
        self._last_request = 0.0
        self._cache: Dict[str, List[SourceFixture]] = {}

    async def _request(self, path: str) -> Optional[Dict[str, Any]]:
        if not self.api_key:
            logger.warning("football-data.org: no API key configured")
            return None
        now = asyncio.get_event_loop().time()
        delta = now - self._last_request
        if delta < self.rate_limit:
            await asyncio.sleep(self.rate_limit - delta)
        self._last_request = asyncio.get_event_loop().time()
        headers = {"X-Auth-Token": self.api_key}
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                resp = await client.get(f"{FOOTBALL_DATA_BASE}{path}", headers=headers)
                if resp.status_code == 200:
                    return resp.json()
                logger.warning(f"football-data.org {resp.status_code}: {resp.text[:200]}")
                return None
        except Exception as e:
            logger.error(f"football-data.org request failed: {e}")
            return None

    async def fetch_fixtures_for_date(self, target_date: date) -> List[SourceFixture]:
        cache_key = target_date.isoformat()
        if cache_key in self._cache:
            return self._cache[cache_key]
        date_str = target_date.strftime("%Y-%m-%d")
        data = await self._request(f"/matches?dateFrom={date_str}&dateTo={date_str}")
        if not data:
            return []
        fixtures = []
        for m in data.get("matches", []):
            try:
                comp = m.get("competition", {}).get("code", "")
                comp_name = COMPETITION_CODES.get(comp, m.get("competition", {}).get("name", "Unknown"))
                utc_date = datetime.fromisoformat(m["utcDate"].replace("Z", "+00:00"))
                home = m.get("homeTeam", {}).get("name", "")
                away = m.get("awayTeam", {}).get("name", "")
                home_id = m.get("homeTeam", {}).get("id", 0)
                away_id = m.get("awayTeam", {}).get("id", 0)
                comp_id = m.get("competition", {}).get("id", 0)
                fid = f"FD-{m.get('id', 0)}"
                fixtures.append(SourceFixture(
                    source_name="football-data.org",
                    source_id=fid,
                    external_id=str(m.get("id", 0)),
                    home_team_name=home,
                    away_team_name=away,
                    competition_name=comp_name,
                    kickoff_date=utc_date.strftime("%Y-%m-%d"),
                    kickoff_time=utc_date.strftime("%H:%M"),
                    kickoff_datetime=utc_date,
                    venue=None,
                    matchday=m.get("matchday"),
                    raw_payload=m,
                ))
            except Exception as e:
                logger.error(f"Error parsing fixture: {e}")
        self._cache[cache_key] = fixtures
        return fixtures

    async def fetch_team_recent_form(self, team_id: str, n: int = 5) -> List[str]:
        if not team_id or team_id == "0":
            return []
        data = await self._request(f"/teams/{team_id}/matches?status=FINISHED&limit={n}")
        if not data:
            return []
        results = []
        for m in data.get("matches", [])[:n]:
            home_id = str(m.get("homeTeam", {}).get("id", 0))
            is_home = home_id == str(team_id)
            score = m.get("score", {}).get("fullTime", {})
            h = score.get("home")
            a = score.get("away")
            if h is None or a is None:
                continue
            if is_home:
                if h > a:
                    results.append("W")
                elif h == a:
                    results.append("D")
                else:
                    results.append("L")
            else:
                if a > h:
                    results.append("W")
                elif h == a:
                    results.append("D")
                else:
                    results.append("L")
        return results

    async def fetch_team_stats(self, team_id: str) -> Dict[str, Any]:
        if not team_id or team_id == "0":
            return {}
        data = await self._request(f"/teams/{team_id}")
        if not data:
            return {}
        return {
            "name": data.get("name"),
            "venue": data.get("venue"),
            "founded": data.get("founded"),
            "club_colors": data.get("clubColors"),
        }


class MockFixtureSource:
    """
    Realistic mock source for development/demo when API key is missing.
    Generates plausible fixtures for the major leagues on the target date.
    """

    LEAGUES = {
        "Premier League": {
            "teams": [
                "Arsenal", "Chelsea", "Liverpool", "Manchester City", "Manchester United",
                "Tottenham", "Newcastle", "Aston Villa", "Brighton", "West Ham",
                "Crystal Palace", "Fulham", "Brentford", "Wolves", "Everton",
                "Nottingham Forest", "Bournemouth", "Sheffield United", "Burnley", "Luton",
            ],
            "avg_goals": 2.85,
        },
        "La Liga": {
            "teams": [
                "Real Madrid", "Barcelona", "Atletico Madrid", "Sevilla", "Real Sociedad",
                "Villarreal", "Real Betis", "Athletic Bilbao", "Valencia", "Osasuna",
                "Girona", "Getafe", "Celta Vigo", "Mallorca", "Rayo Vallecano",
                "Cadiz", "Las Palmas", "Alaves", "Granada", "Valladolid",
            ],
            "avg_goals": 2.65,
        },
        "Bundesliga": {
            "teams": [
                "Bayern Munich", "Borussia Dortmund", "RB Leipzig", "Bayer Leverkusen",
                "Union Berlin", "Eintracht Frankfurt", "Wolfsburg", "Freiburg",
                "Borussia Monchengladbach", "Mainz", "Hoffenheim", "Werder Bremen",
                "Augsburg", "Stuttgart", "Bochum", "Heidenheim", "Darmstadt", "Koln",
            ],
            "avg_goals": 3.05,
        },
        "Serie A": {
            "teams": [
                "Inter Milan", "AC Milan", "Juventus", "Napoli", "Roma",
                "Lazio", "Atalanta", "Fiorentina", "Bologna", "Torino",
                "Monza", "Genoa", "Cagliari", "Lecce", "Udinese",
                "Sassuolo", "Empoli", "Verona", "Salernitana", "Frosinone",
            ],
            "avg_goals": 2.55,
        },
        "Ligue 1": {
            "teams": [
                "Paris Saint-Germain", "Marseille", "Monaco", "Lyon", "Lille",
                "Rennes", "Nice", "Lens", "Strasbourg", "Nantes",
                "Montpellier", "Toulouse", "Brest", "Reims", "Auxerre",
                "Le Havre", "Metz", "Clermont", "Lorient", "Troyes",
            ],
            "avg_goals": 2.55,
        },
        "Eredivisie": {
            "teams": [
                "Ajax", "PSV Eindhoven", "Feyenoord", "AZ Alkmaar", "FC Twente",
                "Vitesse", "FC Utrecht", "Heerenveen", "FC Groningen", "NEC Nijmegen",
                "Sparta Rotterdam", "Fortuna Sittard", "Go Ahead Eagles", "PEC Zwolle",
                "RKC Waalwijk", "Volendam", "Excelsior", "Almere City", "Heracles", "Telstar",
            ],
            "avg_goals": 3.15,
        },
    }

    async def fetch_fixtures_for_date(self, target_date: date) -> List[SourceFixture]:
        import random
        rng = random.Random(int(target_date.strftime("%Y%m%d")) + 42)
        fixtures: List[SourceFixture] = []
        for league_name, info in self.LEAGUES.items():
            teams = info["teams"]
            n_matches = rng.randint(2, 4)
            for i in range(n_matches):
                pair = rng.sample(teams, 2)
                home, away = pair[0], pair[1]
                hour = rng.randint(12, 21)
                minute = rng.choice([0, 15, 30, 45])
                kickoff = datetime.combine(target_date, datetime.min.time()).replace(hour=hour, minute=minute, tzinfo=None)
                fixtures.append(SourceFixture(
                    source_name="mock_source",
                    source_id=f"MOCK-{league_name[:3].upper()}-{target_date.isoformat()}-{i+1:02d}",
                    external_id=f"MOCK-{i+1:02d}",
                    home_team_name=home,
                    away_team_name=away,
                    competition_name=league_name,
                    kickoff_date=target_date.strftime("%Y-%m-%d"),
                    kickoff_time=f"{hour:02d}:{minute:02d}",
                    kickoff_datetime=kickoff,
                    venue=f"{home} Stadium",
                    round=f"Matchday {rng.randint(1, 38)}",
                    matchday=rng.randint(1, 38),
                    raw_payload={"avg_goals": info["avg_goals"], "source": "mock"},
                ))
        return fixtures

    async def fetch_team_recent_form(self, team_id: str, n: int = 5) -> List[str]:
        import random
        rng = random.Random(hash(team_id) & 0xFFFFFFFF)
        return [rng.choice(["W", "D", "L"]) for _ in range(n)]


class AllSportsApiSource:
    """
    Real fetcher for AllSportsAPI (https://allsportsapi.com/).
    Free tier with paid options. Covers football, basketball, cricket, tennis
    with fixtures, livescore, odds, H2H, standings.
    """

    BASE_URL = "https://apiv2.allsportsapi.com/football/"

    # Map AllSportsAPI league names to canonical names
    LEAGUE_NAME_MAP = {
        "Premier League": "Premier League",
        "La Liga": "La Liga",
        "Serie A": "Serie A",
        "Bundesliga": "Bundesliga",
        "Ligue 1": "Ligue 1",
        "Eredivisie": "Eredivisie",
        "Primeira Liga": "Primeira Liga",
        "Championship": "Championship",
        "UEFA Champions League": "Champions League",
        "Europa League": "Europa League",
        "World Cup": "World Cup",
        "Euro Championship": "Euro Championship",
    }

    def __init__(self, api_key: Optional[str] = None, rate_limit: float = 1.0):
        self.api_key = api_key
        self.rate_limit = rate_limit
        self._last_request = 0.0
        self._cache: Dict[str, List[SourceFixture]] = {}

    def _get_current_season(self) -> str:
        today = date.today()
        if today.month >= 8:
            return f"{today.year}/{today.year + 1}"
        else:
            return f"{today.year - 1}/{today.year}"

    async def _request(self, params: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        if not self.api_key:
            logger.warning("allsportsapi: no API key configured")
            return None
        now = asyncio.get_event_loop().time()
        delta = now - self._last_request
        if delta < self.rate_limit:
            await asyncio.sleep(self.rate_limit - delta)
        self._last_request = asyncio.get_event_loop().time()
        params["APIkey"] = self.api_key
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                resp = await client.get(self.BASE_URL, params=params)
                if resp.status_code == 200:
                    return resp.json()
                logger.warning(f"allsportsapi {resp.status_code}: {resp.text[:200]}")
                return None
        except Exception as e:
            logger.error(f"allsportsapi request failed: {e}")
            return None

    async def fetch_fixtures_for_date(self, target_date: date) -> List[SourceFixture]:
        cache_key = target_date.isoformat()
        if cache_key in self._cache:
            return self._cache[cache_key]

        # Fetch a 3-day window to ensure full coverage
        from_date = target_date
        to_date = target_date

        data = await self._request({
            "met": "Fixtures",
            "from": from_date.strftime("%Y-%m-%d"),
            "to": to_date.strftime("%Y-%m-%d"),
        })

        if not data or data.get("success") != 1:
            return []

        fixtures = []
        for m in data.get("result", []):
            try:
                event_date = m.get("event_date", "")
                event_time = m.get("event_time", "00:00")
                kickoff_str = f"{event_date} {event_time}"
                try:
                    kickoff_dt = datetime.strptime(kickoff_str, "%Y-%m-%d %H:%M")
                except ValueError:
                    kickoff_dt = datetime.strptime(event_date, "%Y-%m-%d")

                # Filter to only target date
                if kickoff_dt.date() != target_date:
                    continue

                home = m.get("event_home_team", "")
                away = m.get("event_away_team", "")
                league_name = m.get("league_name", "Unknown")
                comp_name = self.LEAGUE_NAME_MAP.get(league_name, league_name)
                event_key = m.get("event_key", 0)
                country = m.get("country_name", "")

                fixtures.append(SourceFixture(
                    source_name="allsportsapi",
                    source_id=f"AS-{event_key}",
                    external_id=str(event_key),
                    home_team_name=home,
                    away_team_name=away,
                    competition_name=comp_name,
                    kickoff_date=kickoff_dt.strftime("%Y-%m-%d"),
                    kickoff_time=kickoff_dt.strftime("%H:%M"),
                    kickoff_datetime=kickoff_dt,
                    venue=m.get("event_stadium"),
                    round=m.get("league_round"),
                    matchday=None,
                    raw_payload={**m, "country": country, "season": m.get("league_season", "")},
                ))
            except Exception as e:
                logger.error(f"Error parsing allsportsapi fixture: {e}")

        self._cache[cache_key] = fixtures
        logger.info(f"allsportsapi: retrieved {len(fixtures)} fixtures for {target_date}")
        return fixtures

    async def fetch_team_recent_form(self, team_id: str, n: int = 5) -> List[str]:
        """Get team recent form from AllSportsAPI."""
        if not team_id or team_id == "0":
            return []

        data = await self._request({
            "met": "Fixtures",
            "teamId": team_id,
        })

        if not data or data.get("success") != 1:
            return []

        results = []
        for m in data.get("result", [])[:n]:
            final = m.get("event_final_result", "")
            if not final or " - " not in str(final):
                continue
            try:
                parts = final.split(" - ")
                home_score = int(parts[0].strip())
                away_score = int(parts[1].strip())
            except (ValueError, IndexError):
                continue

            is_home = str(m.get("home_team_key")) == str(team_id)
            if is_home:
                if home_score > away_score:
                    results.append("W")
                elif home_score == away_score:
                    results.append("D")
                else:
                    results.append("L")
            else:
                if away_score > home_score:
                    results.append("W")
                elif home_score == away_score:
                    results.append("D")
                else:
                    results.append("L")
        return results

    async def fetch_leagues(self) -> List[Dict[str, Any]]:
        """Fetch all available leagues."""
        data = await self._request({"met": "Leagues"})
        if not data or data.get("success") != 1:
            return []
        return data.get("result", [])

    async def fetch_standings(self, league_id: str) -> List[Dict[str, Any]]:
        """Fetch league standings."""
        data = await self._request({"met": "Standings", "leagueId": league_id})
        if not data or data.get("success") != 1:
            return []
        return data.get("result", {}).get("total", [])

    async def fetch_h2h(self, first_team_id: str, second_team_id: str) -> List[Dict[str, Any]]:
        """Fetch head-to-head data."""
        data = await self._request({
            "met": "H2H",
            "firstTeamId": first_team_id,
            "secondTeamId": second_team_id,
        })
        if not data or data.get("success") != 1:
            return []
        return data.get("result", {}).get("H2H", [])
