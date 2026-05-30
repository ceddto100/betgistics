"""Bet tracking endpoints: log bets, settle them, and view performance."""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..services.betting_math import settle_bet

router = APIRouter(prefix="/api/bets", tags=["bets"])


def _apply_settlement(bet: models.Bet) -> None:
    pl, units = settle_bet(bet.result, bet.stake, bet.odds, bet.units)
    bet.profit_loss = pl
    bet.units_won_lost = units


@router.post("", response_model=schemas.BetOut, status_code=201)
def create_bet(payload: schemas.BetCreate, db: Session = Depends(get_db)) -> models.Bet:
    bet = models.Bet(
        date=payload.date or datetime.utcnow(),
        sport=payload.sport,
        teams=payload.teams,
        bet_type=payload.bet_type,
        pick=payload.pick,
        odds=payload.odds,
        stake=payload.stake,
        units=payload.units,
        result=payload.result,
        notes=payload.notes,
        projected_total=payload.projected_total,
        sportsbook_total=payload.sportsbook_total,
    )
    _apply_settlement(bet)
    db.add(bet)
    _sync_bankroll(db)
    db.commit()
    db.refresh(bet)
    return bet


@router.get("", response_model=list[schemas.BetOut])
def list_bets(db: Session = Depends(get_db)) -> list[models.Bet]:
    return list(db.scalars(select(models.Bet).order_by(models.Bet.date.desc())))


@router.patch("/{bet_id}", response_model=schemas.BetOut)
def update_bet(bet_id: int, payload: schemas.BetUpdate, db: Session = Depends(get_db)) -> models.Bet:
    bet = db.get(models.Bet, bet_id)
    if bet is None:
        raise HTTPException(status_code=404, detail="Bet not found")
    if payload.result is not None:
        bet.result = payload.result
        _apply_settlement(bet)
    if payload.notes is not None:
        bet.notes = payload.notes
    _sync_bankroll(db)
    db.commit()
    db.refresh(bet)
    return bet


@router.delete("/{bet_id}", status_code=204)
def delete_bet(bet_id: int, db: Session = Depends(get_db)) -> None:
    bet = db.get(models.Bet, bet_id)
    if bet is None:
        raise HTTPException(status_code=404, detail="Bet not found")
    db.delete(bet)
    _sync_bankroll(db)
    db.commit()


@router.get("/performance", response_model=schemas.PerformanceSummary)
def performance(db: Session = Depends(get_db)) -> schemas.PerformanceSummary:
    bets = list(db.scalars(select(models.Bet)))
    return _summarize(bets)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _summarize(bets: list[models.Bet]) -> schemas.PerformanceSummary:
    settled = [b for b in bets if b.result in {"win", "loss", "push"}]
    wins = sum(1 for b in settled if b.result == "win")
    losses = sum(1 for b in settled if b.result == "loss")
    pushes = sum(1 for b in settled if b.result == "push")
    pending = sum(1 for b in bets if b.result == "pending")
    decided = wins + losses
    total_staked = sum(b.stake for b in settled)
    profit = sum(b.profit_loss for b in settled)
    units = sum(b.units_won_lost for b in settled)

    def buckets(key) -> list[schemas.PerformanceBucket]:
        groups: dict[str, list[models.Bet]] = {}
        for b in settled:
            groups.setdefault(key(b), []).append(b)
        out = []
        for name, group in groups.items():
            staked = sum(b.stake for b in group)
            pl = sum(b.profit_loss for b in group)
            u = sum(b.units_won_lost for b in group)
            out.append(
                schemas.PerformanceBucket(
                    name=name,
                    bets=len(group),
                    units=round(u, 2),
                    roi=round((pl / staked * 100.0) if staked else 0.0, 2),
                )
            )
        return sorted(out, key=lambda x: x.units, reverse=True)

    return schemas.PerformanceSummary(
        total_bets=len(bets),
        settled_bets=len(settled),
        wins=wins,
        losses=losses,
        pushes=pushes,
        pending=pending,
        win_rate=round((wins / decided * 100.0) if decided else 0.0, 2),
        total_staked=round(total_staked, 2),
        profit_loss=round(profit, 2),
        units_won_lost=round(units, 2),
        roi=round((profit / total_staked * 100.0) if total_staked else 0.0, 2),
        by_sport=buckets(lambda b: b.sport),
        by_bet_type=buckets(lambda b: b.bet_type),
    )


def _sync_bankroll(db: Session) -> None:
    """Keep current bankroll = starting bankroll + realized P/L across all
    settled bets. Flushes pending changes first so the new/edited bet counts."""
    db.flush()
    bankroll = db.get(models.Bankroll, models.DEFAULT_USER)
    if bankroll is None:
        return
    realized = db.scalars(select(models.Bet.profit_loss)).all()
    bankroll.current_bankroll = round(bankroll.starting_bankroll + sum(realized), 2)
