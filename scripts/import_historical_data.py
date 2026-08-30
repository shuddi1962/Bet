"""
Historical Data Import Script

Import football-data.co.uk CSV data into the database.
"""
import asyncio
import csv
import sys
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent / "apps" / "api"))

from app.config import settings
from app.database import AsyncSessionLocal, engine, Base
from app.models import Team, Competition, Season, Fixture, MatchResult, DataSource
from app.models.fixture import FixtureStatus
from app.models.competition import CompetitionTier, CompetitionType
from app.models.data_source import AccessType, LicenseStatus, AutomationStatus
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert


LEAGUE_MAPPINGS = {
    "E0": {"name": "Premier League", "country": "England", "tier": CompetitionTier.TIER_1},
    "E1": {"name": "Championship", "country": "England", "tier": CompetitionTier.TIER_2},
    "E2": {"name": "League One", "country": "England", "tier": CompetitionTier.TIER_3},
    "E3": {"name": "League Two", "country": "England", "tier": CompetitionTier.TIER_4},
    "EC": {"name": "Scottish Premiership", "country": "Scotland", "tier": CompetitionTier.TIER_3},
    "D1": {"name": "Bundesliga", "country": "Germany", "tier": CompetitionTier.TIER_1},
    "I1": {"name": "Serie A", "country": "Italy", "tier": CompetitionTier.TIER_1},
    "F1": {"name": "Ligue 1", "country": "France", "tier": CompetitionTier.TIER_1},
    "SP1": {"name": "La Liga", "country": "Spain", "tier": CompetitionTier.TIER_1},
    "N1": {"name": "Eredivisie", "country": "Netherlands", "tier": CompetitionTier.TIER_2},
    "P1": {"name": "Primeira Liga", "country": "Portugal", "tier": CompetitionTier.TIER_2},
    "B1": {"name": "Belgian Pro League", "country": "Belgium", "tier": CompetitionTier.TIER_3},
    "T1": {"name": "Turkish Super Lig", "country": "Turkey", "tier": CompetitionTier.TIER_3},
    "G1": {"name": "Super League Greece", "country": "Greece", "tier": CompetitionTier.TIER_3},
}


async def init_database():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("Database tables created")


async def seed_data_sources(session):
    source = DataSource(
        name="football-data.co.uk",
        type="historical_csv",
        base_url="https://www.football-data.co.uk/",
        access_type=AccessType.OPEN_DATASET,
        license_status=LicenseStatus.RESEARCH_ONLY,
        automation_status=AutomationStatus.READY,
        coverage="Premier League, Championship, La Liga, Serie A, Bundesliga, Ligue 1, Eredivisie (1993-present)",
        historical_coverage="1993-2026",
        commercial_use=False,
        redistribution_allowed=False,
        enabled=True,
        priority=1,
        notes="Primary historical data source"
    )
    session.add(source)
    await session.commit()
    return source


async def seed_competitions(session):
    competitions = {}
    for code, info in LEAGUE_MAPPINGS.items():
        comp = Competition(
            name=info["name"],
            short_name=info["name"][:10],
            country=info["country"],
            tier=info["tier"],
            competition_type=CompetitionType.LEAGUE,
            active=True
        )
        session.add(comp)
        await session.flush()
        competitions[code] = comp
    await session.commit()
    return competitions


async def import_csv_file(
    session,
    filepath: Path,
    competition_code: str,
    competitions: dict,
    source: DataSource
):
    if not filepath.exists():
        print(f"File not found: {filepath}")
        return 0

    competition = competitions.get(competition_code)
    if not competition:
        print(f"Unknown competition code: {competition_code}")
        return 0

    teams_cache = {}
    imported = 0

    with open(filepath, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)

        for row in reader:
            home_name = row.get("HomeTeam", "").strip()
            away_name = row.get("AwayTeam", "").strip()
            date_str = row.get("Date", "").strip()

            if not home_name or not away_name or not date_str:
                continue

            for team_name in [home_name, away_name]:
                if team_name not in teams_cache:
                    result = await session.execute(
                        select(Team).where(Team.canonical_name == team_name)
                    )
                    team = result.scalar_one_or_none()
                    if not team:
                        team = Team(
                            canonical_name=team_name,
                            short_name=team_name[:10],
                            country=competition.country,
                            active=True
                        )
                        session.add(team)
                        await session.flush()
                    teams_cache[team_name] = team

            home_team = teams_cache[home_name]
            away_team = teams_cache[away_name]

            try:
                date = datetime.strptime(date_str, "%d/%m/%Y")
            except ValueError:
                try:
                    date = datetime.strptime(date_str, "%Y-%m-%d")
                except ValueError:
                    print(f"Invalid date: {date_str}")
                    continue

            result = await session.execute(
                select(Fixture).where(
                    Fixture.home_team_id == home_team.id,
                    Fixture.away_team_id == away_team.id,
                    Fixture.scheduled_kickoff_utc == date
                )
            )
            existing = result.scalar_one_or_none()

            if not existing:
                fixture = Fixture(
                    competition_id=competition.id,
                    home_team_id=home_team.id,
                    away_team_id=away_team.id,
                    scheduled_kickoff_utc=date,
                    status=FixtureStatus.FINISHED,
                    source_confidence=1.0
                )
                session.add(fixture)
                await session.flush()

                match_result = MatchResult(
                    fixture_id=fixture.id,
                    home_goals=int(row.get("FTHG", 0) or 0),
                    away_goals=int(row.get("FTAG", 0) or 0),
                    home_xg=None,
                    away_xg=None,
                    home_shots=int(row.get("HS", 0) or 0),
                    away_shots=int(row.get("AS", 0) or 0),
                    home_shots_on_target=int(row.get("HST", 0) or 0),
                    away_shots_on_target=int(row.get("AST", 0) or 0),
                    home_corners=int(row.get("HC", 0) or 0),
                    away_corners=int(row.get("AC", 0) or 0),
                    home_cards=(int(row.get("HY", 0) or 0) + int(row.get("HR", 0) or 0)),
                    away_cards=(int(row.get("AY", 0) or 0) + int(row.get("AR", 0) or 0)),
                    home_fouls=int(row.get("HF", 0) or 0),
                    away_fouls=int(row.get("AF", 0) or 0),
                    referee=row.get("Referee") or None
                )
                session.add(match_result)
                imported += 1

                if imported % 100 == 0:
                    await session.commit()
                    print(f"  Imported {imported} matches...")

        await session.commit()

    return imported


async def main():
    print("Starting historical data import...")
    print(f"Database URL: {settings.DATABASE_URL}")

    await init_database()

    async with AsyncSessionLocal() as session:
        print("\n1. Seeding data sources...")
        source = await seed_data_sources(session)
        print("   Done")

        print("\n2. Seeding competitions...")
        competitions = await seed_competitions(session)
        print(f"   Created {len(competitions)} competitions")

        data_dir = Path(__file__).parent.parent.parent / "data" / "raw"

        if not data_dir.exists():
            print(f"\nData directory not found: {data_dir}")
            print("Run the football-data.co.uk collector first to download CSV files.")
            return

        print("\n3. Importing match data...")
        total_imported = 0

        for competition_code in LEAGUE_MAPPINGS.keys():
            filepath = data_dir / f"{competition_code}.csv"
            if filepath.exists():
                print(f"\n  Processing {competition_code}...")
                count = await import_csv_file(
                    session, filepath, competition_code, competitions, source
                )
                print(f"  Imported {count} matches from {filepath.name}")
                total_imported += count

        print(f"\n=== Import Complete ===")
        print(f"Total matches imported: {total_imported}")


if __name__ == "__main__":
    asyncio.run(main())
