"""
Initial Data Source Seeds
"""
from app.models.data_source import DataSource, AccessType, LicenseStatus, AutomationStatus

INITIAL_DATA_SOURCES = [
    {
        "name": "football-data.co.uk",
        "type": "historical_csv",
        "base_url": "https://www.football-data.co.uk/",
        "access_type": AccessType.OPEN_DATASET,
        "license_status": LicenseStatus.RESEARCH_ONLY,
        "automation_status": AutomationStatus.READY,
        "rate_limit": "Not applicable (CSV download)",
        "coverage": "Premier League, Championship, La Liga, Serie A, Bundesliga, Ligue 1, Eredivisie, etc. (1993-present)",
        "historical_coverage": "1993-2026",
        "commercial_use": False,
        "redistribution_allowed": False,
        "enabled": True,
        "priority": 1,
        "notes": "Primary historical data source. Check current license terms before commercial use."
    },
    {
        "name": "openfootball",
        "type": "github_dataset",
        "base_url": "https://github.com/footballcsv",
        "access_type": AccessType.OPEN_DATASET,
        "license_status": LicenseStatus.CC0,
        "automation_status": AutomationStatus.NOT_TESTED,
        "rate_limit": "Not applicable (GitHub)",
        "coverage": "Major European leagues, World Cup, European Championship",
        "historical_coverage": "Varies by league",
        "commercial_use": True,
        "redistribution_allowed": True,
        "enabled": False,
        "priority": 2,
        "notes": "Public domain dataset. Evaluate completeness before use."
    },
    {
        "name": "football-data.org",
        "type": "rest_api",
        "base_url": "https://www.football-data.org/",
        "access_type": AccessType.FREE_API,
        "license_status": LicenseStatus.PERSONAL_USE,
        "automation_status": AutomationStatus.READY,
        "rate_limit": "10 requests/minute (free tier)",
        "coverage": "12 competitions (Premier League, La Liga, Bundesliga, Serie A, etc.)",
        "historical_coverage": "Current season only",
        "commercial_use": False,
        "redistribution_allowed": False,
        "enabled": False,
        "priority": 3,
        "notes": "API key required. Free tier for personal use only."
    },
    {
        "name": "thesportsdb",
        "type": "rest_api",
        "base_url": "https://www.thesportsdb.com/",
        "access_type": AccessType.FREE_API,
        "license_status": LicenseStatus.PERSONAL_USE,
        "automation_status": AutomationStatus.NOT_TESTED,
        "rate_limit": "Unknown",
        "coverage": "International leagues, teams, players",
        "historical_coverage": "Unknown",
        "commercial_use": False,
        "redistribution_allowed": False,
        "enabled": False,
        "priority": 5,
        "notes": "Evaluate terms and data quality before enabling."
    },
    {
        "name": "the-odds-api",
        "type": "rest_api",
        "base_url": "https://the-odds-api.com/",
        "access_type": AccessType.FREE_API,
        "license_status": LicenseStatus.PERSONAL_USE,
        "automation_status": AutomationStatus.NOT_TESTED,
        "rate_limit": "500 requests/month (free tier)",
        "coverage": "Major bookmakers, multiple markets",
        "historical_coverage": "Limited in free tier",
        "commercial_use": False,
        "redistribution_allowed": False,
        "enabled": False,
        "priority": 4,
        "notes": "Good for odds comparison. API key required."
    }
]
