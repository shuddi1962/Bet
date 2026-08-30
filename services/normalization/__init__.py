"""
Normalization Package
"""
from services.normalization.team_resolver import TeamResolver, TeamCandidate
from services.normalization.competition_resolver import CompetitionResolver, CompetitionCandidate

__all__ = [
    "TeamResolver",
    "TeamCandidate",
    "CompetitionResolver",
    "CompetitionCandidate",
]
