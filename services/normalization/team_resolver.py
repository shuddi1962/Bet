"""
Team Resolver - Canonical Team Identity

Maps any external team name variation to a canonical team ID.
Handles aliases like "Man United", "Man Utd", "Manchester United", "MUN".
"""
from typing import Optional, Dict, List
from dataclasses import dataclass
import re
import logging
from difflib import SequenceMatcher

logger = logging.getLogger(__name__)


@dataclass
class TeamCandidate:
    """Candidate team for resolution."""
    canonical_id: int
    canonical_name: str
    short_name: str
    country: str
    confidence: float = 0.0
    match_source: str = ""  # 'exact', 'alias', 'fuzzy', 'short_name'


class TeamResolver:
    """
    Resolves external team names to canonical team IDs.

    Strategy:
    1. Exact match on canonical name
    2. Exact match on short name
    3. Match on registered aliases
    4. Fuzzy match (Levenshtein-like) with confidence threshold
    5. Return None if no confident match
    """

    def __init__(self, fuzzy_threshold: float = 0.85):
        self.fuzzy_threshold = fuzzy_threshold
        self.alias_map: Dict[str, int] = {}  # normalized alias -> canonical_id
        self.teams: Dict[int, dict] = {}  # canonical_id -> team info
        self._load_initial_aliases()

    def _load_initial_aliases(self):
        """Load well-known team aliases for the major leagues."""
        # These are the common team aliases across multiple sources
        # Format: canonical_name -> list of aliases
        self._known_aliases = {
            "Manchester United": ["Man United", "Man Utd", "Manchester Utd", "MUN", "Man U", "Red Devils"],
            "Manchester City": ["Man City", "Manchester C", "MCI", "City", "Citizens"],
            "Tottenham Hotspur": ["Tottenham", "Spurs", "THFC", "TOT"],
            "Arsenal": ["ARS", "Gunners", "AFC", "Arsenal FC"],
            "Chelsea": ["CHE", "Blues", "Chelsea FC", "CFC"],
            "Liverpool": ["LIV", "Reds", "Liverpool FC", "LFC", "Pool"],
            "Everton": ["EVE", "Toffees", "Everton FC"],
            "Newcastle United": ["Newcastle", "Newcastle Utd", "NUFC", "Magpies", "Newcastle U"],
            "West Ham United": ["West Ham", "West Ham Utd", "WHUFC", "Hammers", "WHU"],
            "Aston Villa": ["Villa", "AVFC", "AVL"],
            "Brighton & Hove Albion": ["Brighton", "BHAFC", "BHA", "Seagulls"],
            "Crystal Palace": ["Palace", "CPFC", "CRY", "Eagles"],
            "Fulham": ["FUL", "FFC", "Cottagers"],
            "Wolverhampton Wanderers": ["Wolves", "WOL", "WWFC", "Wanderers"],
            "Nottingham Forest": ["Nottm Forest", "Forest", "NFFC", "NOT"],
            "Bournemouth": ["AFCB", "Cherries", "BOU"],
            "Brentford": ["BRE", "BFC", "Bees"],
            "Leicester City": ["Leicester", "LCFC", "LEI", "Foxes"],
            "Leeds United": ["Leeds", "LUFC", "LEE", "Whites"],
            "Southampton": ["SOU", "SFC", "Saints"],
            "Ipswich Town": ["Ipswich", "ITFC", "IPS"],
            "Real Madrid": ["Real", "RMA", "Los Blancos", "Madrid"],
            "Barcelona": ["Barca", "BAR", "FCB", "Blaugrana", "Barça"],
            "Atlético Madrid": ["Atletico", "ATM", "ATM Madrid", "Colchoneros", "Atlético de Madrid"],
            "Sevilla": ["SEV", "SFC", "Nervión"],
            "Real Sociedad": ["Sociedad", "RSO", "Real Soc"],
            "Real Betis": ["Betis", "BET", "RBB"],
            "Athletic Club": ["Athletic Bilbao", "Athletic", "ATH", "Bilbao"],
            "Villarreal": ["VIL", "Yellow Submarine", "El Submarino"],
            "Valencia": ["VAL", "VCF", "Los Che"],
            "Bayern Munich": ["Bayern", "FCB", "FC Bayern", "Bayern München", "B04", "FCB"],
            "Borussia Dortmund": ["Dortmund", "BVB", "Borrusia Dortmund", "Die Schwarzgelben"],
            "Bayer Leverkusen": ["Leverkusen", "B04", "Bayer 04", "Werkself"],
            "RB Leipzig": ["Leipzig", "RBL", "Die Roten Bullen"],
            "Eintracht Frankfurt": ["Frankfurt", "SGE", "Eintracht"],
            "VfB Stuttgart": ["Stuttgart", "VFB"],
            "Juventus": ["Juve", "JUV", "Old Lady", "Vecchia Signora"],
            "AC Milan": ["Milan", "ACM", "Rossoneri"],
            "Inter Milan": ["Inter", "INT", "Internazionale", "Nerazzurri"],
            "Napoli": ["NAP", "SSC Napoli", "Partenopei"],
            "Roma": ["AS Roma", "ROM", "Giallorossi"],
            "Lazio": ["LAZ", "Biancocelesti"],
            "Atalanta": ["ATA", "La Dea"],
            "Paris Saint-Germain": ["PSG", "Paris SG", "Paris", "Les Parisiens"],
            "Marseille": ["OM", "Olympique de Marseille", "OM"],
            "Lyon": ["OL", "Olympique Lyonnais", "Gones"],
            "Monaco": ["ASM", "AS Monaco", "Monegasques"],
            "Lille": ["LOSC", "Lille OSC", "Les Dogues"],
            "Ajax": ["AFC Ajax", "AJA", "Godenzonen"],
            "PSV Eindhoven": ["PSV", "PSV"],
            "Feyenoord": ["FEY", "Het Legioen"],
            "Porto": ["FC Porto", "POR", "Dragões"],
            "Benfica": ["SL Benfica", "BEN", "Águias"],
            "Sporting CP": ["Sporting", "SCP", "Leões", "Sporting Lisbon"],
            "Club Brugge": ["Bruges", "CLU", "Blauw-Zwart"],
            "Celtic": ["CEL", "Bhoys", "Hoops"],
            "Rangers": ["RAN", "Gers", "The Light Blues"],
        }

        # Build normalized alias map
        for canonical, aliases in self._known_aliases.items():
            self.alias_map[self._normalize(canonical)] = -len(self.teams) - 1  # temp negative ID
            for alias in aliases:
                self.alias_map[self._normalize(alias)] = -len(self.teams) - 1
            self.teams[-len(self.teams) - 1] = {
                "canonical_name": canonical,
                "short_name": self._short_name(canonical),
                "country": self._infer_country(canonical)
            }

    def _normalize(self, name: str) -> str:
        """Normalize a team name for comparison."""
        if not name:
            return ""
        # Lowercase
        n = name.lower().strip()
        # Common replacements
        replacements = {
            " fc": "",
            " f.c.": "",
            " cf": "",
            " afc": "",
            " sc": "",
            " afc": "",
            " utd": "united",
            " utd.": "united",
            " ut": "united",
            " rsc": "",
            " sv": "",
            " bsc": "",
            " vfb": "stuttgart",  # VfB -> Stuttgart
            " vfl": "",
            " 04": "leverkusen",  # "Bayer 04" -> Leverkusen
            " munich": "munchen",
            " munich ": " munchen ",
        }
        for old, new in replacements.items():
            n = n.replace(old, new)
        # Remove punctuation
        n = re.sub(r'[^\w\s]', '', n)
        # Collapse spaces
        n = " ".join(n.split())
        return n

    def _short_name(self, name: str) -> str:
        """Derive a short name from canonical."""
        # If contains "United", "City", "Town" -> use first word
        for kw in ["United", "City", "Town", "Wanderers", "Albion"]:
            if kw in name:
                return name.replace(kw, "").strip()
        return name.split()[0] if name else ""

    def _infer_country(self, name: str) -> str:
        """Infer country from team name (best-effort)."""
        england_teams = [
            "Manchester", "Liverpool", "Arsenal", "Chelsea", "Tottenham",
            "Everton", "Newcastle", "West Ham", "Aston Villa", "Brighton",
            "Crystal Palace", "Fulham", "Wolverhampton", "Nottingham",
            "Bournemouth", "Brentford", "Leicester", "Leeds", "Southampton", "Ipswich"
        ]
        spain_teams = ["Real Madrid", "Barcelona", "Atlético", "Sevilla", "Valencia", "Villarreal", "Real Sociedad", "Real Betis", "Athletic"]
        germany_teams = ["Bayern", "Dortmund", "Leverkusen", "Leipzig", "Frankfurt", "Stuttgart"]
        italy_teams = ["Juventus", "AC Milan", "Inter Milan", "Napoli", "Roma", "Lazio", "Atalanta"]
        france_teams = ["Paris Saint-Germain", "Marseille", "Lyon", "Monaco", "Lille"]
        netherlands_teams = ["Ajax", "PSV Eindhoven", "Feyenoord"]
        portugal_teams = ["Porto", "Benfica", "Sporting CP"]
        belgium_teams = ["Club Brugge"]
        scotland_teams = ["Celtic", "Rangers"]

        for t in england_teams:
            if t in name:
                return "England"
        for t in spain_teams:
            if t in name:
                return "Spain"
        for t in germany_teams:
            if t in name:
                return "Germany"
        for t in italy_teams:
            if t in name:
                return "Italy"
        for t in france_teams:
            if t in name:
                return "France"
        for t in netherlands_teams:
            if t in name:
                return "Netherlands"
        for t in portugal_teams:
            if t in name:
                return "Portugal"
        for t in belgium_teams:
            if t in name:
                return "Belgium"
        for t in scotland_teams:
            if t in name:
                return "Scotland"
        return "Unknown"

    def register_team(self, canonical_id: int, canonical_name: str, short_name: str = None, country: str = None, aliases: List[str] = None):
        """Register a team in the resolver (when loaded from database)."""
        self.teams[canonical_id] = {
            "canonical_name": canonical_name,
            "short_name": short_name or self._short_name(canonical_name),
            "country": country or "Unknown"
        }
        self.alias_map[self._normalize(canonical_name)] = canonical_id
        if short_name:
            self.alias_map[self._normalize(short_name)] = canonical_id
        for alias in (aliases or []):
            self.alias_map[self._normalize(alias)] = canonical_id

    def resolve(self, name: str, country_hint: str = None) -> Optional[TeamCandidate]:
        """
        Resolve external team name to canonical team.

        Args:
            name: External team name (any variation)
            country_hint: Optional country to disambiguate

        Returns:
            TeamCandidate or None if no confident match
        """
        if not name:
            return None

        normalized = self._normalize(name)

        # 1. Exact match on alias map
        if normalized in self.alias_map:
            canonical_id = self.alias_map[normalized]
            if canonical_id in self.teams:
                team = self.teams[canonical_id]
                return TeamCandidate(
                    canonical_id=canonical_id if canonical_id > 0 else 0,
                    canonical_name=team["canonical_name"],
                    short_name=team["short_name"],
                    country=team["country"],
                    confidence=1.0,
                    match_source="exact"
                )

        # 2. Fuzzy match
        best_candidate = None
        best_score = 0.0

        for alias_norm, canonical_id in self.alias_map.items():
            if canonical_id not in self.teams:
                continue

            score = SequenceMatcher(None, normalized, alias_norm).ratio()

            # Apply country hint boost
            if country_hint and self.teams[canonical_id]["country"] == country_hint:
                score += 0.05

            if score > best_score:
                best_score = score
                team = self.teams[canonical_id]
                best_candidate = TeamCandidate(
                    canonical_id=canonical_id if canonical_id > 0 else 0,
                    canonical_name=team["canonical_name"],
                    short_name=team["short_name"],
                    country=team["country"],
                    confidence=score,
                    match_source="fuzzy"
                )

        if best_candidate and best_score >= self.fuzzy_threshold:
            return best_candidate

        # No confident match
        logger.debug(f"Could not resolve team name: {name!r} (normalized: {normalized!r})")
        return None

    def get_known_canonical_names(self) -> List[str]:
        """Get list of known canonical team names."""
        return [
            team["canonical_name"]
            for canonical_id, team in self.teams.items()
            if canonical_id > 0
        ]
