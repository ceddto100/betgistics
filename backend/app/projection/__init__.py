"""Betgistics MLB projection engine -- transparent, modular, testable."""

from .engine import project_matchup
from .types import (
    Bullpen,
    GameEnvironment,
    MatchupInput,
    ProjectionResult,
    StartingPitcher,
    TeamOffense,
)

__all__ = [
    "project_matchup",
    "MatchupInput",
    "TeamOffense",
    "StartingPitcher",
    "Bullpen",
    "GameEnvironment",
    "ProjectionResult",
]
