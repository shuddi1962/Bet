"""
Initial Competition Seeds
"""
from app.models.competition import Competition, CompetitionTier, CompetitionType

INITIAL_COMPETITIONS = [
    # Tier 1 - Top European Leagues
    {
        "name": "Premier League",
        "short_name": "EPL",
        "country": "England",
        "tier": CompetitionTier.TIER_1,
        "competition_type": CompetitionType.LEAGUE,
        "external_api_id": "PL"
    },
    {
        "name": "La Liga",
        "short_name": "LaLiga",
        "country": "Spain",
        "tier": CompetitionTier.TIER_1,
        "competition_type": CompetitionType.LEAGUE,
        "external_api_id": "PD"
    },
    {
        "name": "Bundesliga",
        "short_name": "BL",
        "country": "Germany",
        "tier": CompetitionTier.TIER_1,
        "competition_type": CompetitionType.LEAGUE,
        "external_api_id": "BL1"
    },
    {
        "name": "Serie A",
        "short_name": "SerieA",
        "country": "Italy",
        "tier": CompetitionTier.TIER_1,
        "competition_type": CompetitionType.LEAGUE,
        "external_api_id": "SA"
    },
    {
        "name": "Ligue 1",
        "short_name": "Ligue1",
        "country": "France",
        "tier": CompetitionTier.TIER_1,
        "competition_type": CompetitionType.LEAGUE,
        "external_api_id": "FL1"
    },
    # Tier 2 - Major Secondary Leagues
    {
        "name": "Eredivisie",
        "short_name": "Eredivisie",
        "country": "Netherlands",
        "tier": CompetitionTier.TIER_2,
        "competition_type": CompetitionType.LEAGUE,
        "external_api_id": "NL1"
    },
    {
        "name": "Primeira Liga",
        "short_name": "LigaNOS",
        "country": "Portugal",
        "tier": CompetitionTier.TIER_2,
        "competition_type": CompetitionType.LEAGUE,
        "external_api_id": "PO1"
    },
    {
        "name": "Championship",
        "short_name": "EC",
        "country": "England",
        "tier": CompetitionTier.TIER_2,
        "competition_type": CompetitionType.LEAGUE,
        "external_api_id": "ELC"
    },
    # Tier 3 - Other Notable Leagues
    {
        "name": "Scottish Premiership",
        "short_name": "SPL",
        "country": "Scotland",
        "tier": CompetitionTier.TIER_3,
        "competition_type": CompetitionType.LEAGUE,
        "external_api_id": "SC0"
    },
    {
        "name": "Belgian Pro League",
        "short_name": "JPL",
        "country": "Belgium",
        "tier": CompetitionTier.TIER_3,
        "competition_type": CompetitionType.LEAGUE,
        "external_api_id": "BE1"
    },
    {
        "name": "Turkish Super Lig",
        "short_name": "TSL",
        "country": "Turkey",
        "tier": CompetitionTier.TIER_3,
        "competition_type": CompetitionType.LEAGUE,
        "external_api_id": "TR1"
    },
    # Tier 4 - Additional Leagues
    {
        "name": "Austrian Bundesliga",
        "short_name": "ABL",
        "country": "Austria",
        "tier": CompetitionTier.TIER_4,
        "competition_type": CompetitionType.LEAGUE,
        "external_api_id": "AT1"
    },
    {
        "name": "Swiss Super League",
        "short_name": "SSL",
        "country": "Switzerland",
        "tier": CompetitionTier.TIER_4,
        "competition_type": CompetitionType.LEAGUE,
        "external_api_id": "CFL"
    },
]
