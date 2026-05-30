"""
Pydantic request/response models for the Betgistics API.

These are the validated boundary of the system. They mirror the engine's
dataclasses but add validation, examples and JSON serialization. Keeping them
separate from the pure engine types means we can evolve the API contract
without touching the math.
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


# ---------------------------------------------------------------------------
# Projection request models
# ---------------------------------------------------------------------------
class TeamOffenseIn(BaseModel):
    runs_per_game: Optional[float] = Field(None, ge=0, le=15)
    wrc_plus: Optional[float] = Field(None, ge=0, le=250)
    woba: Optional[float] = Field(None, ge=0, le=1)
    iso: Optional[float] = Field(None, ge=0, le=1)
    k_pct: Optional[float] = Field(None, ge=0, le=60, description="Batter strikeout %")
    bb_pct: Optional[float] = Field(None, ge=0, le=30, description="Batter walk %")


class StartingPitcherIn(BaseModel):
    era: Optional[float] = Field(None, ge=0, le=20)
    fip: Optional[float] = Field(None, ge=0, le=20)
    whip: Optional[float] = Field(None, ge=0, le=5)
    k_pct: Optional[float] = Field(None, ge=0, le=60, description="Pitcher strikeout %")
    bb_pct: Optional[float] = Field(None, ge=0, le=30, description="Pitcher walk %")
    hr_per_9: Optional[float] = Field(None, ge=0, le=6)


class BullpenIn(BaseModel):
    era: Optional[float] = Field(None, ge=0, le=20)
    fip: Optional[float] = Field(None, ge=0, le=20)
    whip: Optional[float] = Field(None, ge=0, le=5)
    usage_last_3_days_ip: Optional[float] = Field(None, ge=0, le=40)


class GameEnvironmentIn(BaseModel):
    park_factor: Optional[float] = Field(None, ge=70, le=130)
    temperature_f: Optional[float] = Field(None, ge=-10, le=120)
    wind_speed_mph: Optional[float] = Field(None, ge=0, le=60)
    wind_direction: Optional[Literal["out", "in", "cross", "none", "calm", "crosswind"]] = None
    home_lineup_confirmed: bool = False
    away_lineup_confirmed: bool = False
    home_key_bats_out: int = Field(0, ge=0, le=9)
    away_key_bats_out: int = Field(0, ge=0, le=9)


class MatchupRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "home_team": "Rockies",
                "away_team": "Reds",
                "sportsbook_total": 10.5,
                "home_offense": {"runs_per_game": 4.9, "wrc_plus": 102, "woba": 0.325, "iso": 0.17, "k_pct": 23, "bb_pct": 8},
                "away_offense": {"runs_per_game": 4.7, "wrc_plus": 99, "woba": 0.318, "iso": 0.16, "k_pct": 24, "bb_pct": 8},
                "home_starter": {"era": 5.1, "fip": 5.0, "whip": 1.45, "k_pct": 18, "bb_pct": 9, "hr_per_9": 1.6},
                "away_starter": {"era": 4.8, "fip": 4.7, "whip": 1.38, "k_pct": 20, "bb_pct": 8, "hr_per_9": 1.4},
                "home_bullpen": {"era": 4.6, "fip": 4.5, "whip": 1.4, "usage_last_3_days_ip": 11},
                "away_bullpen": {"era": 4.3, "fip": 4.2, "whip": 1.3, "usage_last_3_days_ip": 8},
                "environment": {"park_factor": 112, "temperature_f": 85, "wind_speed_mph": 12, "wind_direction": "out", "home_lineup_confirmed": True, "away_lineup_confirmed": True},
            }
        }
    )

    home_team: str = Field(..., min_length=1, max_length=60)
    away_team: str = Field(..., min_length=1, max_length=60)
    sportsbook_total: float = Field(..., gt=0, le=30)

    home_offense: TeamOffenseIn = Field(default_factory=TeamOffenseIn)
    away_offense: TeamOffenseIn = Field(default_factory=TeamOffenseIn)
    home_starter: StartingPitcherIn = Field(default_factory=StartingPitcherIn)
    away_starter: StartingPitcherIn = Field(default_factory=StartingPitcherIn)
    home_bullpen: BullpenIn = Field(default_factory=BullpenIn)
    away_bullpen: BullpenIn = Field(default_factory=BullpenIn)
    environment: GameEnvironmentIn = Field(default_factory=GameEnvironmentIn)


# ---------------------------------------------------------------------------
# Projection response models
# ---------------------------------------------------------------------------
class FactorOut(BaseModel):
    name: str
    value: float
    note: str


class TeamProjectionOut(BaseModel):
    team: str
    projected_runs: float
    factors: list[FactorOut]


class DriverOut(BaseModel):
    label: str
    impact: float
    direction: str


class ProjectionResponse(BaseModel):
    home_team: str
    away_team: str
    home_projection: TeamProjectionOut
    away_projection: TeamProjectionOut
    projected_total: float
    sportsbook_total: float
    edge: float
    lean: Literal["over", "under", "no_bet"]
    edge_strength: Literal["none", "lean", "strong", "very_strong"]
    confidence: float
    drivers: list[DriverOut]
    explanation: str


# ---------------------------------------------------------------------------
# Bet tracking models
# ---------------------------------------------------------------------------
BetResult = Literal["pending", "win", "loss", "push"]


class BetCreate(BaseModel):
    date: Optional[datetime] = None
    sport: str = Field("MLB", max_length=20)
    teams: str = Field(..., min_length=1, max_length=120)
    bet_type: str = Field(..., max_length=40, description="e.g. over, under, spread, moneyline, prop")
    pick: str = Field(..., max_length=120)
    odds: int = Field(..., description="American odds, e.g. -110 or +135")
    stake: float = Field(..., gt=0, description="Risked amount in dollars")
    units: Optional[float] = Field(None, ge=0, description="Stake expressed in units")
    result: BetResult = "pending"
    notes: Optional[str] = Field(None, max_length=2000)
    projected_total: Optional[float] = None
    sportsbook_total: Optional[float] = None


class BetUpdate(BaseModel):
    result: Optional[BetResult] = None
    notes: Optional[str] = Field(None, max_length=2000)


class BetOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    date: datetime
    sport: str
    teams: str
    bet_type: str
    pick: str
    odds: int
    stake: float
    units: Optional[float]
    result: BetResult
    profit_loss: float
    units_won_lost: float
    notes: Optional[str]
    projected_total: Optional[float]
    sportsbook_total: Optional[float]


class PerformanceBucket(BaseModel):
    name: str
    bets: int
    units: float
    roi: float


class PerformanceSummary(BaseModel):
    total_bets: int
    settled_bets: int
    wins: int
    losses: int
    pushes: int
    pending: int
    win_rate: float
    total_staked: float
    profit_loss: float
    units_won_lost: float
    roi: float
    by_sport: list[PerformanceBucket]
    by_bet_type: list[PerformanceBucket]


# ---------------------------------------------------------------------------
# Bankroll models
# ---------------------------------------------------------------------------
class BankrollState(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    starting_bankroll: float
    current_bankroll: float
    unit_percent: float = Field(..., description="Unit size as % of bankroll")
    max_daily_risk_percent: float
    stop_loss_percent: float
    profit_goal_percent: float


class BankrollUpdate(BaseModel):
    starting_bankroll: Optional[float] = Field(None, gt=0)
    current_bankroll: Optional[float] = Field(None, ge=0)
    unit_percent: Optional[float] = Field(None, gt=0, le=25)
    max_daily_risk_percent: Optional[float] = Field(None, gt=0, le=100)
    stop_loss_percent: Optional[float] = Field(None, gt=0, le=100)
    profit_goal_percent: Optional[float] = Field(None, gt=0, le=1000)


class StakeRecommendation(BaseModel):
    unit_size: float
    recommended_stake: float
    units_risked: float
    edge_strength: str
    risk_level: str
    daily_risk_remaining: float
    warnings: list[str]


# ---------------------------------------------------------------------------
# AI assistant models
# ---------------------------------------------------------------------------
class ExplainRequest(BaseModel):
    projection: ProjectionResponse
    question: Optional[str] = Field(None, max_length=500)


class ExplainResponse(BaseModel):
    answer: str
    source: Literal["llm", "rule_based"]
