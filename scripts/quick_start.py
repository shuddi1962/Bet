"""
Quick Start Script - Initializes the database and seeds initial data
"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "apps" / "api"))

from app.database import AsyncSessionLocal, engine, Base
from app.models import DataSource, Competition
from app.models.data_source import AccessType, LicenseStatus, AutomationStatus
from app.models.competition import CompetitionTier, CompetitionType
from app.seeds import INITIAL_DATA_SOURCES, INITIAL_COMPETITIONS
from sqlalchemy import select


async def init_database():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("[OK] Database tables created")


async def seed_data_sources(session):
    existing = await session.execute(select(DataSource))
    if existing.scalars().first():
        print("[OK] Data sources already seeded")
        return

    for source_data in INITIAL_DATA_SOURCES:
        source = DataSource(**source_data)
        session.add(source)
    await session.commit()
    print(f"[OK] Seeded {len(INITIAL_DATA_SOURCES)} data sources")


async def seed_competitions(session):
    existing = await session.execute(select(Competition))
    if existing.scalars().first():
        print("[OK] Competitions already seeded")
        return

    for comp_data in INITIAL_COMPETITIONS:
        competition = Competition(**comp_data)
        session.add(competition)
    await session.commit()
    print(f"[OK] Seeded {len(INITIAL_COMPETITIONS)} competitions")


async def main():
    print("=" * 60)
    print("FOOTBALL INTELLIGENCE - Quick Start Initialization")
    print("=" * 60)

    print("\n[1/3] Initializing database...")
    await init_database()

    async with AsyncSessionLocal() as session:
        print("\n[2/3] Seeding data sources...")
        await seed_data_sources(session)

        print("\n[3/3] Seeding competitions...")
        await seed_competitions(session)

    print("\n" + "=" * 60)
    print("Initialization complete!")
    print("=" * 60)
    print("\nNext steps:")
    print("1. Start the API: uvicorn app.main:app --reload")
    print("2. Start the frontend: cd ../../web && npm run dev")
    print("3. Visit http://localhost:3000")
    print("\nTo import historical data:")
    print("  python scripts/import_historical_data.py")


if __name__ == "__main__":
    asyncio.run(main())
