"""Pure betting math: American-odds payouts, settlement, and stake sizing.

Kept separate and dependency-free so it can be unit-tested in isolation and
reused by both the bets and bankroll routers.
"""

from __future__ import annotations


def american_to_decimal(odds: int) -> float:
    """Convert American odds to a decimal multiplier on the stake (profit per
    $1 risked). -110 -> 0.909, +150 -> 1.5."""
    if odds == 0:
        return 0.0
    if odds > 0:
        return odds / 100.0
    return 100.0 / abs(odds)


def implied_probability(odds: int) -> float:
    """Break-even win probability implied by American odds (includes vig)."""
    if odds > 0:
        return 100.0 / (odds + 100.0)
    return abs(odds) / (abs(odds) + 100.0)


def settle_bet(result: str, stake: float, odds: int, units: float | None) -> tuple[float, float]:
    """Return (profit_loss, units_won_lost) for a settled bet.

    win  -> profit = stake * decimal_multiplier
    loss -> profit = -stake
    push -> profit = 0
    pending -> 0 (not settled yet)
    """
    if result == "win":
        profit = stake * american_to_decimal(odds)
    elif result == "loss":
        profit = -stake
    else:  # push or pending
        profit = 0.0

    if units and units > 0 and stake > 0:
        units_delta = profit / (stake / units)  # profit expressed in units
    else:
        units_delta = 0.0
    return round(profit, 2), round(units_delta, 2)


# ---------------------------------------------------------------------------
# Stake sizing
# ---------------------------------------------------------------------------
# Fraction of one unit to risk by model edge strength. Conservative by design:
# Betgistics encourages discipline over chasing.
EDGE_STAKE_MULTIPLIER = {
    "none": 0.0,
    "lean": 1.0,
    "strong": 1.5,
    "very_strong": 2.0,
}

RISK_LEVEL = {
    "none": "no bet",
    "lean": "standard",
    "strong": "elevated",
    "very_strong": "aggressive",
}


def recommend_stake(
    current_bankroll: float,
    unit_percent: float,
    max_daily_risk_percent: float,
    edge_strength: str,
    confidence: float,
    already_risked_today: float,
) -> dict:
    """Recommend a responsible stake for a given edge.

    Stake = one unit * edge multiplier * confidence, then capped by the
    remaining daily risk budget. Returns a dict matching StakeRecommendation.
    """
    unit_size = round(current_bankroll * unit_percent / 100.0, 2)
    multiplier = EDGE_STAKE_MULTIPLIER.get(edge_strength, 0.0)
    raw_stake = unit_size * multiplier * max(0.0, min(1.0, confidence))

    daily_budget = current_bankroll * max_daily_risk_percent / 100.0
    daily_remaining = max(0.0, daily_budget - already_risked_today)

    warnings: list[str] = []
    recommended = raw_stake
    if recommended > daily_remaining:
        recommended = daily_remaining
        warnings.append(
            "Stake capped by your daily risk limit. Consider passing rather than overextending."
        )
    if edge_strength == "none":
        warnings.append("Model shows no actionable edge -- the disciplined play is no bet.")
    if confidence < 0.6:
        warnings.append("Low data confidence -- treat this projection with extra caution.")

    recommended = round(max(0.0, recommended), 2)
    return {
        "unit_size": unit_size,
        "recommended_stake": recommended,
        "units_risked": round(recommended / unit_size, 2) if unit_size else 0.0,
        "edge_strength": edge_strength,
        "risk_level": RISK_LEVEL.get(edge_strength, "unknown"),
        "daily_risk_remaining": round(daily_remaining, 2),
        "warnings": warnings,
    }
