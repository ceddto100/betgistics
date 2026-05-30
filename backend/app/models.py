"""SQLAlchemy ORM models for bet tracking and bankroll state.

The MVP is single-user (no auth) -- there is one bankroll row and a flat list
of bets. A user_id column is included on both so multi-user auth can be layered
in later without a migration headache.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base

DEFAULT_USER = "local"


class Bet(Base):
    __tablename__ = "bets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[str] = mapped_column(String(64), default=DEFAULT_USER, index=True)
    date: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    sport: Mapped[str] = mapped_column(String(20), default="MLB")
    teams: Mapped[str] = mapped_column(String(120))
    bet_type: Mapped[str] = mapped_column(String(40))
    pick: Mapped[str] = mapped_column(String(120))
    odds: Mapped[int] = mapped_column(Integer)
    stake: Mapped[float] = mapped_column(Float)
    units: Mapped[float | None] = mapped_column(Float, nullable=True)
    result: Mapped[str] = mapped_column(String(10), default="pending")
    # profit_loss / units_won_lost are derived on settlement and stored so
    # performance queries stay simple and fast.
    profit_loss: Mapped[float] = mapped_column(Float, default=0.0)
    units_won_lost: Mapped[float] = mapped_column(Float, default=0.0)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    projected_total: Mapped[float | None] = mapped_column(Float, nullable=True)
    sportsbook_total: Mapped[float | None] = mapped_column(Float, nullable=True)


class Bankroll(Base):
    __tablename__ = "bankroll"

    user_id: Mapped[str] = mapped_column(String(64), primary_key=True, default=DEFAULT_USER)
    starting_bankroll: Mapped[float] = mapped_column(Float, default=1000.0)
    current_bankroll: Mapped[float] = mapped_column(Float, default=1000.0)
    unit_percent: Mapped[float] = mapped_column(Float, default=1.0)
    max_daily_risk_percent: Mapped[float] = mapped_column(Float, default=5.0)
    stop_loss_percent: Mapped[float] = mapped_column(Float, default=15.0)
    profit_goal_percent: Mapped[float] = mapped_column(Float, default=25.0)
