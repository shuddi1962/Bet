"""
Competition Resolver - Canonical Competition Identity

Maps external competition names to canonical competition IDs.
"""
from typing import Optional, Dict, List
from dataclasses import dataclass
import re
import logging
from difflib import SequenceMatcher

logger = logging.getLogger(__name__)


@dataclass
class CompetitionCandidate:
    canonical_id: int
    name: str
    short_name: str
    country: str
    tier: str
    confidence: float = 0.0
    match_source: str = ""


class CompetitionResolver:
    """Resolves external competition names to canonical competition IDs."""

    def __init__(self, fuzzy_threshold: float = 0.85):
        self.fuzzy_threshold = fuzzy_threshold
        self.competitions: Dict[int, dict] = {}
        self.alias_map: Dict[str, int] = {}
        self._load_initial_competitions()

    def _load_initial_competitions(self):
        """Load well-known competitions."""
        self._initial = [
            # Tier 1
            ("Premier League", "EPL", "England", "tier_1", ["EPL", "English Premier League", "Prem", "Premier", "PL"]),
            ("La Liga", "LaLiga", "Spain", "tier_1", ["La Liga", "Liga", "LaLiga", "Primera Division", "La Liga EA Sports", "La Liga Santander"]),
            ("Bundesliga", "BL", "Germany", "tier_1", ["Bundesliga", "BL1", "Buli", "1. Bundesliga", "German Bundesliga"]),
            ("Serie A", "SA", "Italy", "tier_1", ["Serie A", "Serie A TIM", "Italian Serie A", "SA", "Italian Football League"]),
            ("Ligue 1", "L1", "France", "tier_1", ["Ligue 1", "L1", "French Ligue 1", "Ligue 1 Uber Eats"]),
            # Tier 2
            ("Eredivisie", "ED", "Netherlands", "tier_2", ["Eredivisie", "Dutch Eredivisie", "ED"]),
            ("Primeira Liga", "PL", "Portugal", "tier_2", ["Primeira Liga", "Liga Portugal", "Portuguese League", "Liga NOS", "Liga Portugal Betclic"]),
            ("Championship", "CH", "England", "tier_2", ["Championship", "EFL Championship", "English Championship"]),
            # Tier 3
            ("Scottish Premiership", "SPL", "Scotland", "tier_3", ["Scottish Premiership", "SPL", "SPFL", "Scottish Premier League", "Cinch Premiership"]),
            ("Belgian Pro League", "BPL", "Belgium", "tier_3", ["Belgian Pro League", "Jupiler Pro League", "Jupiler League", "BPL"]),
            ("Turkish Super Lig", "TSL", "Turkey", "tier_3", ["Turkish Super Lig", "Süper Lig", "TSL", "Trendiyol Süper Lig"]),
            # Tier 4
            ("Austrian Bundesliga", "AB", "Austria", "tier_4", ["Austrian Bundesliga", "Ö Bundesliga", "Admiral Bundesliga"]),
            ("Swiss Super League", "SSL", "Switzerland", "tier_4", ["Swiss Super League", "Credit Suisse Super League", "Brack.ch Super League"]),
            ("Brazilian Serie A", "BSA", "Brazil", "tier_2", ["Brazilian Serie A", "Brasileirão", "Brasileirao", "BSA", "Serie A Brazil"]),
            ("Argentine Primera División", "APD", "Argentina", "tier_2", ["Argentine Primera División", "Liga Profesional", "Argentine Primera", "APD"]),
            ("MLS", "MLS", "United States", "tier_3", ["MLS", "Major League Soccer", "American MLS"]),
            # International
            ("UEFA Champions League", "UCL", "International", "tier_1", ["Champions League", "UCL", "UEFA Champions League", "UCL", "European Cup"]),
            ("UEFA Europa League", "UEL", "International", "tier_2", ["Europa League", "UEL", "UEFA Europa League"]),
            ("UEFA Conference League", "UECL", "International", "tier_2", ["Conference League", "UECL", "UEFA Europa Conference League"]),
            ("FIFA World Cup", "WC", "International", "tier_1", ["World Cup", "FIFA World Cup", "WC", "World Cup 2026"]),
            ("UEFA European Championship", "EURO", "International", "tier_1", ["Euro 2024", "EURO", "UEFA Euro", "European Championship", "Euros"]),
        ]

        for i, (name, short, country, tier, aliases) in enumerate(self._initial, 1):
            comp_id = i
            self.competitions[comp_id] = {
                "name": name,
                "short_name": short,
                "country": country,
                "tier": tier
            }
            for alias in [name] + aliases:
                self.alias_map[self._normalize(alias)] = comp_id

    def _normalize(self, name: str) -> str:
        """Normalize competition name."""
        if not name:
            return ""
        n = name.lower().strip()
        replacements = {
            " fc": "",
            " f.c.": "",
            " cf": "",
        }
        for old, new in replacements.items():
            n = n.replace(old, new)
        n = re.sub(r'[^\w\s]', '', n)
        n = " ".join(n.split())
        return n

    def register_competition(self, canonical_id: int, name: str, short_name: str, country: str, tier: str, aliases: List[str] = None):
        """Register a competition from database."""
        self.competitions[canonical_id] = {
            "name": name,
            "short_name": short_name,
            "country": country,
            "tier": tier
        }
        for alias in [name] + (aliases or []):
            self.alias_map[self._normalize(alias)] = canonical_id

    def resolve(self, name: str, country_hint: str = None) -> Optional[CompetitionCandidate]:
        """Resolve external competition name to canonical."""
        if not name:
            return None

        normalized = self._normalize(name)

        # Exact match
        if normalized in self.alias_map:
            comp_id = self.alias_map[normalized]
            comp = self.competitions[comp_id]
            return CompetitionCandidate(
                canonical_id=comp_id,
                name=comp["name"],
                short_name=comp["short_name"],
                country=comp["country"],
                tier=comp["tier"],
                confidence=1.0,
                match_source="exact"
            )

        # Fuzzy match
        best_candidate = None
        best_score = 0.0

        for alias_norm, comp_id in self.alias_map.items():
            if comp_id not in self.competitions:
                continue

            score = SequenceMatcher(None, normalized, alias_norm).ratio()
            if country_hint and self.competitions[comp_id]["country"] == country_hint:
                score += 0.05

            if score > best_score:
                best_score = score
                comp = self.competitions[comp_id]
                best_candidate = CompetitionCandidate(
                    canonical_id=comp_id,
                    name=comp["name"],
                    short_name=comp["short_name"],
                    country=comp["country"],
                    tier=comp["tier"],
                    confidence=score,
                    match_source="fuzzy"
                )

        if best_candidate and best_score >= self.fuzzy_threshold:
            return best_candidate

        return None
