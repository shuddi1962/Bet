"""
Football-Data.co.uk Historical Data Collector
"""
import httpx
import csv
import io
from datetime import datetime
from typing import Dict, List, Optional
from pathlib import Path
from services.ingestion.base import DataCollector, CollectorResponse
import logging

logger = logging.getLogger(__name__)


class FootballDataUKCollector(DataCollector):
    source_name = "football-data.co.uk"
    base_url = "https://www.football-data.co.uk"

    league_codes = {
        "E0": "Premier League",
        "E1": "Championship",
        "E2": "League One",
        "E3": "League Two",
        "EC": "Scottish Premiership",
        "D1": "Bundesliga",
        "D2": "2 Bundesliga",
        "I1": "Serie A",
        "I2": "Serie B",
        "F1": "Ligue 1",
        "F2": "Ligue 2",
        "SP1": "La Liga",
        "SP2": "La Liga 2",
        "N1": "Eredivisie",
        "P1": "Primeira Liga",
        "B1": "Belgian Pro League",
        "G1": "Super League Greece",
        "T1": "Turkish Super Lig",
        "RUS1": "Russian Premier League",
        "UKR1": "Ukrainian Premier League",
        "R1": "Romanian Liga I",
        "A1": "Austrian Bundesliga",
        "C1": "Swiss Super League",
    }

    def __init__(self, data_dir: str = "data/raw"):
        super().__init__(max_retries=3, timeout=60)
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)

    async def fetch(self, league_code: str, season: Optional[str] = None) -> CollectorResponse:
        """Fetch CSV data for a league"""
        url = f"{self.base_url}/data/{league_code}.csv"

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(url)

                if response.status_code == 200:
                    return CollectorResponse(
                        success=True,
                        data=response.content.decode("utf-8"),
                        source=self.source_name,
                    )
                else:
                    return CollectorResponse(
                        success=False,
                        error=f"HTTP {response.status_code}",
                        source=self.source_name,
                    )
        except Exception as e:
            return CollectorResponse(
                success=False,
                error=str(e),
                source=self.source_name,
            )

    def normalize(self, raw_data: str) -> Dict[str, List[Dict]]:
        """Parse CSV data into structured format"""
        records = []
        reader = csv.DictReader(io.StringIO(raw_data))

        for row in reader:
            record = {
                "div": row.get("Div", ""),
                "season": row.get("Season", ""),
                "date": row.get("Date", ""),
                "home_team": row.get("HomeTeam", ""),
                "away_team": row.get("AwayTeam", ""),
                "full_time_home_goals": self._safe_int(row.get("FTHG")),
                "full_time_away_goals": self._safe_int(row.get("FTAG")),
                "full_time_result": row.get("FTR"),
                "half_time_home_goals": self._safe_int(row.get("HTHG")),
                "half_time_away_goals": self._safe_int(row.get("HTAG")),
                "half_time_result": row.get("HTR"),
                "referee": row.get("Referee", ""),
                "home_shots": self._safe_int(row.get("HS")),
                "away_shots": self._safe_int(row.get("AS")),
                "home_shots_on_target": self._safe_int(row.get("HST")),
                "away_shots_on_target": self._safe_int(row.get("AST")),
                "home_corners": self._safe_int(row.get("HC")),
                "away_corners": self._safe_int(row.get("AC")),
                "home_yellow_cards": self._safe_int(row.get("HY")),
                "away_yellow_cards": self._safe_int(row.get("AY")),
                "home_red_cards": self._safe_int(row.get("HR")),
                "away_red_cards": self._safe_int(row.get("AR")),
                "home_fouls": self._safe_int(row.get("HF")),
                "away_fouls": self._safe_int(row.get("AF")),
                "bookmaker_home_win_close": self._safe_float(row.get("PSCH")),
                "bookmaker_draw_close": self._safe_float(row.get("PSCD")),
                "bookmaker_away_win_close": self._safe_float(row.get("PSCA")),
                "source": self.source_name,
                "retrieved_at": datetime.utcnow().isoformat(),
            }
            records.append(record)

        return {"records": records, "league_code": records[0]["div"] if records else None}

    def validate(self, data: Dict[str, List[Dict]]) -> bool:
        """Validate normalized data has required fields"""
        if "records" not in data:
            return False
        if not data["records"]:
            return False

        required_fields = ["date", "home_team", "away_team", "full_time_home_goals", "full_time_away_goals"]
        for record in data["records"][:5]:
            if not all(record.get(field) is not None for field in required_fields):
                return False
        return True

    def store(self, data: Dict[str, List[Dict]]) -> bool:
        """Save parsed data to file"""
        try:
            league_code = data.get("league_code", "unknown")
            filepath = self.data_dir / f"{league_code}_raw.csv"

            if filepath.exists():
                self.logger.info(f"File exists, appending: {filepath}")
            else:
                with open(filepath, "w", newline="", encoding="utf-8") as f:
                    if data["records"]:
                        writer = csv.DictWriter(f, fieldnames=data["records"][0].keys())
                        writer.writeheader()
                self.logger.info(f"Created new file: {filepath}")

            with open(filepath, "a", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=data["records"][0].keys())
                writer.writerows(data["records"])

            self.logger.info(f"Saved {len(data['records'])} records to {filepath}")
            return True
        except Exception as e:
            self.logger.error(f"Storage error: {e}")
            return False

    @staticmethod
    def _safe_int(value) -> Optional[int]:
        try:
            return int(value) if value and value.strip() else None
        except (ValueError, TypeError):
            return None

    @staticmethod
    def _safe_float(value) -> Optional[float]:
        try:
            return float(value) if value and value.strip() else None
        except (ValueError, TypeError):
            return None
