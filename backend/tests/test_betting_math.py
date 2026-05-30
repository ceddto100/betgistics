"""Unit tests for the pure betting math helpers."""

import pytest

from app.services.betting_math import (
    american_to_decimal,
    implied_probability,
    recommend_stake,
    settle_bet,
)


def test_american_to_decimal():
    assert american_to_decimal(100) == pytest.approx(1.0)
    assert american_to_decimal(-110) == pytest.approx(0.909, abs=0.001)
    assert american_to_decimal(150) == pytest.approx(1.5)


def test_implied_probability():
    assert implied_probability(-110) == pytest.approx(0.524, abs=0.001)
    assert implied_probability(100) == pytest.approx(0.5)


def test_settle_win_loss_push():
    pl, units = settle_bet("win", stake=50, odds=-110, units=1)
    assert pl == pytest.approx(45.45, abs=0.01)
    assert units == pytest.approx(0.91, abs=0.01)

    pl, units = settle_bet("loss", stake=50, odds=-110, units=1)
    assert pl == -50.0
    assert units == -1.0

    pl, units = settle_bet("push", stake=50, odds=-110, units=1)
    assert pl == 0.0


def test_recommend_stake_scales_with_edge_and_confidence():
    base = dict(
        current_bankroll=1000, unit_percent=1, max_daily_risk_percent=5,
        already_risked_today=0,
    )
    lean = recommend_stake(edge_strength="lean", confidence=1.0, **base)
    strong = recommend_stake(edge_strength="strong", confidence=1.0, **base)
    assert strong["recommended_stake"] > lean["recommended_stake"]

    low_conf = recommend_stake(edge_strength="lean", confidence=0.5, **base)
    assert low_conf["recommended_stake"] < lean["recommended_stake"]
    assert any("confidence" in w.lower() for w in low_conf["warnings"])


def test_recommend_stake_no_bet_is_zero():
    rec = recommend_stake(
        current_bankroll=1000, unit_percent=1, max_daily_risk_percent=5,
        edge_strength="none", confidence=1.0, already_risked_today=0,
    )
    assert rec["recommended_stake"] == 0.0


def test_recommend_stake_respects_daily_cap():
    rec = recommend_stake(
        current_bankroll=1000, unit_percent=2, max_daily_risk_percent=3,
        edge_strength="very_strong", confidence=1.0, already_risked_today=25,
    )
    # Daily budget = 30, already risked 25 -> at most 5 left.
    assert rec["recommended_stake"] <= 5.0
    assert any("daily risk limit" in w.lower() for w in rec["warnings"])
