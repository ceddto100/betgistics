"""
Plain dataclasses describing the inputs and outputs of the MLB projection
engine. These are intentionally framework-free (no Pydantic, no SQLAlchemy) so
the engine stays pure and trivially unit-testable. The API layer maps its
validated Pydantic request models into these.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class TeamOffense:
    """Season-to-date offensive profile for one team."""

    runs_per_game: Optional[float] = None
    wrc_plus: Optional[float] = None
    woba: Optional[float] = None
    iso: Optional[float] = None
    k_pct: Optional[float] = None   # batter strikeout rate, e.g. 22.5
    bb_pct: Optional[float] = None  # batter walk rate, e.g. 8.5


@dataclass
class StartingPitcher:
    """Profile for one team's listed starting pitcher."""

    era: Optional[float] = None
    fip: Optional[float] = None
    whip: Optional[float] = None
    k_pct: Optional[float] = None   # pitcher strikeout rate
    bb_pct: Optional[float] = None  # pitcher walk rate
    hr_per_9: Optional[float] = None


@dataclass
class Bullpen:
    """Profile for one team's bullpen, including recent usage/fatigue."""

    era: Optional[float] = None
    fip: Optional[float] = None
    whip: Optional[float] = None
    # Relief innings thrown over the last ~3 days. Used as a fatigue proxy:
    # a heavily-used pen is more vulnerable late.
    usage_last_3_days_ip: Optional[float] = None


@dataclass
class GameEnvironment:
    """Park, weather and lineup context shared by both teams."""

    park_factor: Optional[float] = None       # 100 == neutral
    temperature_f: Optional[float] = None
    wind_speed_mph: Optional[float] = None
    wind_direction: Optional[str] = None      # out / in / cross / none
    home_lineup_confirmed: bool = False
    away_lineup_confirmed: bool = False
    home_key_bats_out: int = 0
    away_key_bats_out: int = 0


@dataclass
class MatchupInput:
    """Everything the engine needs to project a single game."""

    home_team: str
    away_team: str
    sportsbook_total: float

    home_offense: TeamOffense = field(default_factory=TeamOffense)
    away_offense: TeamOffense = field(default_factory=TeamOffense)
    home_starter: StartingPitcher = field(default_factory=StartingPitcher)
    away_starter: StartingPitcher = field(default_factory=StartingPitcher)
    home_bullpen: Bullpen = field(default_factory=Bullpen)
    away_bullpen: Bullpen = field(default_factory=Bullpen)
    environment: GameEnvironment = field(default_factory=GameEnvironment)


@dataclass
class FactorBreakdown:
    """A single named multiplier and a plain-language note explaining it."""

    name: str
    value: float       # the multiplier applied (1.0 == neutral)
    note: str


@dataclass
class TeamProjection:
    """Projected runs for one team plus the factors that produced it."""

    team: str
    projected_runs: float
    factors: list[FactorBreakdown]


@dataclass
class StatDriver:
    """A human-readable driver of the result, ranked by impact."""

    label: str
    impact: float       # signed contribution to the total, in runs
    direction: str      # "over" or "under"


@dataclass
class ProjectionResult:
    """The full, explainable output of the engine for one matchup."""

    home_team: str
    away_team: str
    home_projection: TeamProjection
    away_projection: TeamProjection
    projected_total: float
    sportsbook_total: float
    edge: float                 # projected_total - sportsbook_total
    lean: str                   # "over" | "under" | "no_bet"
    edge_strength: str          # "none" | "lean" | "strong" | "very_strong"
    confidence: float           # 0..1, reflects data completeness
    drivers: list[StatDriver]
    explanation: str            # short, plain-language summary
