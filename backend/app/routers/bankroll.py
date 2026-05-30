"""Bankroll management endpoints: state, settings, and stake recommendations."""

from __future__ import annotations

from datetime import datetime, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..services.betting_math import recommend_stake

router = APIRouter(prefix="/api/bankroll", tags=["bankroll"])


def _get_or_create(db: Session) -> models.Bankroll:
    bankroll = db.get(models.Bankroll, models.DEFAULT_USER)
    if bankroll is None:
        bankroll = models.Bankroll(user_id=models.DEFAULT_USER)
        db.add(bankroll)
        db.commit()
        db.refresh(bankroll)
    return bankroll


@router.get("", response_model=schemas.BankrollState)
def get_bankroll(db: Session = Depends(get_db)) -> models.Bankroll:
    return _get_or_create(db)


@router.put("", response_model=schemas.BankrollState)
def update_bankroll(payload: schemas.BankrollUpdate, db: Session = Depends(get_db)) -> models.Bankroll:
    bankroll = _get_or_create(db)
    for field_name, value in payload.model_dump(exclude_unset=True).items():
        setattr(bankroll, field_name, value)
    db.commit()
    db.refresh(bankroll)
    return bankroll


@router.get("/recommend", response_model=schemas.StakeRecommendation)
def recommend(
    edge_strength: str = "lean",
    confidence: float = 1.0,
    db: Session = Depends(get_db),
) -> schemas.StakeRecommendation:
    """Recommend a responsible stake for a given model edge, respecting unit
    size and the remaining daily risk budget."""
    bankroll = _get_or_create(db)

    # Sum stakes already risked today (UTC) to enforce the daily limit.
    since = datetime.utcnow() - timedelta(hours=24)
    risked_today = sum(
        db.scalars(
            select(models.Bet.stake).where(models.Bet.date >= since)
        ).all()
    )

    rec = recommend_stake(
        current_bankroll=bankroll.current_bankroll,
        unit_percent=bankroll.unit_percent,
        max_daily_risk_percent=bankroll.max_daily_risk_percent,
        edge_strength=edge_strength,
        confidence=confidence,
        already_risked_today=risked_today,
    )
    return schemas.StakeRecommendation(**rec)
