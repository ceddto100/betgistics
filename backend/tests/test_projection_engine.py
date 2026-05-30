"""
Unit tests for the MLB projection engine.

These pin down the behaviours that make the model trustworthy:
  * a league-average matchup in a neutral park reproduces the baseline total,
  * strong pitching pulls the projection down (under), weak pitching + hitting
    weather pulls it up (over),
  * small edges are marked no-bet,
  * missing data lowers confidence but never crashes,
  * no single stat can blow past the clamps.
"""

import math

import pytest

from app.projection import config as C
from app.projection import (
    Bullpen,
    GameEnvironment,
    MatchupInput,
    StartingPitcher,
    TeamOffense,
    project_matchup,
)
from app.projection.engine import (
    calculate_offense_score,
    calculate_pitcher_adjustment,
    calculate_weather_adjustment,
    determine_lean,
)


def league_average_offense() -> TeamOffense:
    a = C.LEAGUE_AVERAGES
    return TeamOffense(
        runs_per_game=a["runs_per_game"],
        wrc_plus=a["wrc_plus"],
        woba=a["woba"],
        iso=a["iso"],
        k_pct=a["offense_k_pct"],
        bb_pct=a["offense_bb_pct"],
    )


def league_average_starter() -> StartingPitcher:
    a = C.LEAGUE_AVERAGES
    return StartingPitcher(
        era=a["era"],
        fip=a["fip"],
        whip=a["whip"],
        k_pct=a["pitcher_k_pct"],
        bb_pct=a["pitcher_bb_pct"],
        hr_per_9=a["hr_per_9"],
    )


def league_average_bullpen() -> Bullpen:
    a = C.LEAGUE_AVERAGES
    return Bullpen(
        era=a["bullpen_era"],
        fip=a["bullpen_fip"],
        whip=a["bullpen_whip"],
        usage_last_3_days_ip=9.0,
    )


def neutral_env() -> GameEnvironment:
    return GameEnvironment(
        park_factor=100.0,
        temperature_f=72.0,
        wind_speed_mph=0.0,
        wind_direction="none",
        home_lineup_confirmed=True,
        away_lineup_confirmed=True,
    )


def average_matchup(total: float) -> MatchupInput:
    return MatchupInput(
        home_team="Home",
        away_team="Away",
        sportsbook_total=total,
        home_offense=league_average_offense(),
        away_offense=league_average_offense(),
        home_starter=league_average_starter(),
        away_starter=league_average_starter(),
        home_bullpen=league_average_bullpen(),
        away_bullpen=league_average_bullpen(),
        environment=neutral_env(),
    )


def test_league_average_reproduces_baseline():
    """An average matchup should project ~ 2x the per-team baseline."""
    result = project_matchup(average_matchup(total=9.0))
    expected = 2 * C.LEAGUE_AVG_RUNS_PER_TEAM
    assert math.isclose(result.projected_total, expected, abs_tol=0.05)


def test_average_matchup_unit_factors_are_neutral():
    score = calculate_offense_score(league_average_offense())
    assert math.isclose(score, 1.0, abs_tol=1e-6)
    pitch = calculate_pitcher_adjustment(league_average_starter())
    assert math.isclose(pitch, 1.0, abs_tol=1e-6)


def test_average_matchup_is_no_bet_when_total_matches():
    result = project_matchup(average_matchup(total=9.0))
    assert result.lean == "no_bet"
    assert result.edge_strength == "none"


def test_strong_pitching_creates_under_lean():
    m = average_matchup(total=9.0)
    ace = StartingPitcher(era=2.40, fip=2.60, whip=0.95, k_pct=33.0, bb_pct=5.0, hr_per_9=0.6)
    m.home_starter = ace
    m.away_starter = ace
    result = project_matchup(m)
    assert result.projected_total < 9.0
    assert result.lean == "under"


def test_weak_pitching_and_hot_weather_creates_over_lean():
    m = average_matchup(total=9.0)
    batting_practice = StartingPitcher(
        era=6.20, fip=6.00, whip=1.65, k_pct=14.0, bb_pct=12.0, hr_per_9=2.2
    )
    m.home_starter = batting_practice
    m.away_starter = batting_practice
    m.environment.temperature_f = 95.0
    m.environment.wind_speed_mph = 15.0
    m.environment.wind_direction = "out"
    result = project_matchup(m)
    assert result.projected_total > 9.0
    assert result.lean == "over"
    assert result.edge_strength in {"strong", "very_strong"}


def test_wind_direction_flips_weather_factor():
    out = neutral_env()
    out.wind_speed_mph = 20.0
    out.wind_direction = "out"
    blowing_in = neutral_env()
    blowing_in.wind_speed_mph = 20.0
    blowing_in.wind_direction = "in"
    assert calculate_weather_adjustment(out) > 1.0
    assert calculate_weather_adjustment(blowing_in) < 1.0


def test_determine_lean_thresholds():
    assert determine_lean(0.2) == ("no_bet", "none")
    assert determine_lean(0.7)[0] == "over"
    assert determine_lean(-0.7)[0] == "under"
    assert determine_lean(1.2)[1] == "strong"
    assert determine_lean(2.0)[1] == "very_strong"


def test_missing_data_lowers_confidence_without_crashing():
    m = MatchupInput(
        home_team="Home",
        away_team="Away",
        sportsbook_total=8.5,
        # everything else defaults to None / empty
    )
    result = project_matchup(m)
    assert 0.0 <= result.confidence <= 1.0
    assert result.confidence < 0.9
    # With no inputs, factors are all neutral -> baseline total.
    assert math.isclose(result.projected_total, 2 * C.LEAGUE_AVG_RUNS_PER_TEAM, abs_tol=0.05)


def test_no_single_stat_can_break_clamp():
    """An absurd ISO should not send the offense factor to the moon."""
    crazy = league_average_offense()
    crazy.iso = 5.0  # impossible
    score = calculate_offense_score(crazy)
    assert C.OFFENSE_CLAMP[0] <= score <= C.OFFENSE_CLAMP[1]


def test_result_has_drivers_and_explanation():
    m = average_matchup(total=7.5)
    m.home_starter = StartingPitcher(era=6.0, fip=6.0, whip=1.6, k_pct=15.0, bb_pct=12.0, hr_per_9=2.0)
    result = project_matchup(m)
    assert result.drivers
    assert isinstance(result.explanation, str) and result.explanation
    assert "lean" in result.explanation.lower() or "no bet" in result.explanation.lower()
