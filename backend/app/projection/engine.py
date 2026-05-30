"""
MLB over/under projection engine.

Design goals (per the Betgistics spec):
  * Transparent, not a black box -- every number is explainable.
  * Modular -- one small function per concept, easy to test and tune.
  * No single stat can overpower the projection (everything is clamped).
  * Graceful with missing data (falls back to league average, lowers
    confidence rather than crashing).

Approach: start every team at the league-average runs baseline, then apply a
chain of multiplicative factors (offense, opposing starter, opposing bullpen,
park, weather, lineup). Multipliers are centered on 1.0 so "league average in
a neutral park" reproduces the baseline. Factors are blended from normalized
per-stat deviations and clamped.

    team_runs = baseline
              * offense_factor
              * opposing_pitching_factor   (starter blended with bullpen)
              * park_factor
              * weather_factor
              * lineup_factor

The opposing pitching factor is the run-*prevention* lens: a strong opposing
staff produces a factor < 1.0 and suppresses the team's runs.
"""

from __future__ import annotations

from . import config as C
from .types import (
    Bullpen,
    FactorBreakdown,
    GameEnvironment,
    MatchupInput,
    ProjectionResult,
    StartingPitcher,
    StatDriver,
    TeamOffense,
    TeamProjection,
)


# ---------------------------------------------------------------------------
# Normalization helpers
# ---------------------------------------------------------------------------
def _clamp(value: float, bounds: tuple[float, float]) -> float:
    low, high = bounds
    return max(low, min(high, value))


def _stat_multiplier(
    value: float | None,
    league_avg: float,
    sensitivity: float,
    higher_is_more_runs: bool,
) -> float:
    """
    Convert one stat into a run multiplier centered on 1.0.

    The multiplier scales with the stat's *relative* deviation from league
    average, so stats on very different scales (wRC+ ~100 vs ISO ~0.16) can be
    blended fairly. Missing values return a neutral 1.0.

    higher_is_more_runs:
        True  -> a value above league average pushes runs up (e.g. wRC+).
        False -> a value above league average pushes runs down (e.g. ERA for
                 the pitching lens, or batter K% for the offense lens).
    """
    if value is None or league_avg == 0:
        return 1.0
    relative_dev = (value - league_avg) / league_avg
    if not higher_is_more_runs:
        relative_dev = -relative_dev
    return 1.0 + sensitivity * relative_dev


def _blend(multipliers_with_weights: list[tuple[float, float]]) -> float:
    """Weighted average of multipliers. Weights need not sum to 1 (we
    renormalize), which keeps things correct when some stats are missing."""
    total_weight = sum(w for _, w in multipliers_with_weights)
    if total_weight == 0:
        return 1.0
    return sum(m * w for m, w in multipliers_with_weights) / total_weight


# ---------------------------------------------------------------------------
# calculate_offense_score()
# ---------------------------------------------------------------------------
def calculate_offense_score(offense: TeamOffense) -> float:
    """Blended offensive run multiplier for a team (>1.0 == above-average
    offense). K% is inverted (more strikeouts == fewer runs)."""
    parts: list[tuple[float, float]] = []
    spec = [
        ("runs_per_game", offense.runs_per_game, True),
        ("wrc_plus", offense.wrc_plus, True),
        ("woba", offense.woba, True),
        ("iso", offense.iso, True),
        ("offense_k_pct", offense.k_pct, False),
        ("offense_bb_pct", offense.bb_pct, True),
    ]
    for key, value, higher_is_more in spec:
        if value is None:
            continue
        mult = _stat_multiplier(
            value, C.LEAGUE_AVERAGES[key], C.OFFENSE_SENSITIVITY, higher_is_more
        )
        parts.append((mult, C.OFFENSE_WEIGHTS[key]))
    return _clamp(_blend(parts), C.OFFENSE_CLAMP)


# ---------------------------------------------------------------------------
# calculate_pitcher_adjustment()
# ---------------------------------------------------------------------------
def calculate_pitcher_adjustment(pitcher: StartingPitcher) -> float:
    """Run-prevention multiplier for an opposing starter (<1.0 == strong
    starter who suppresses the other team's runs)."""
    parts: list[tuple[float, float]] = []
    # higher_is_more_runs is from the *batting* team's perspective:
    #   ERA/FIP/WHIP/HR9/BB% up -> opponent scores more (True)
    #   K% up -> opponent scores less (False)
    spec = [
        ("era", pitcher.era, True),
        ("fip", pitcher.fip, True),
        ("whip", pitcher.whip, True),
        ("pitcher_k_pct", pitcher.k_pct, False),
        ("pitcher_bb_pct", pitcher.bb_pct, True),
        ("hr_per_9", pitcher.hr_per_9, True),
    ]
    for key, value, higher_is_more in spec:
        if value is None:
            continue
        mult = _stat_multiplier(
            value, C.LEAGUE_AVERAGES[key], C.PITCHING_SENSITIVITY, higher_is_more
        )
        parts.append((mult, C.STARTER_WEIGHTS[key]))
    return _clamp(_blend(parts), C.PITCHING_CLAMP)


# ---------------------------------------------------------------------------
# calculate_bullpen_adjustment()
# ---------------------------------------------------------------------------
def calculate_bullpen_adjustment(bullpen: Bullpen) -> float:
    """Run-prevention multiplier for an opposing bullpen, nudged upward by
    recent heavy usage (a tired pen gives up more late runs)."""
    parts: list[tuple[float, float]] = []
    spec = [
        ("bullpen_era", bullpen.era, True),
        ("bullpen_fip", bullpen.fip, True),
        ("bullpen_whip", bullpen.whip, True),
    ]
    for key, value, higher_is_more in spec:
        if value is None:
            continue
        mult = _stat_multiplier(
            value, C.LEAGUE_AVERAGES[key], C.PITCHING_SENSITIVITY, higher_is_more
        )
        parts.append((mult, C.BULLPEN_WEIGHTS[key]))
    factor = _blend(parts)

    # Fatigue: relief IP over the last 3 days. ~3 IP/day is normal (one team's
    # worth across a few arms); beyond that we add up to a few percent.
    if bullpen.usage_last_3_days_ip is not None:
        excess = max(0.0, bullpen.usage_last_3_days_ip - 9.0)
        factor *= 1.0 + min(0.06, 0.01 * excess)

    return _clamp(factor, C.PITCHING_CLAMP)


def _combine_pitching(starter_factor: float, bullpen_factor: float) -> float:
    """Blend the starter and bullpen run-prevention multipliers by the share
    of the game each is responsible for."""
    return (
        starter_factor * C.STARTER_SHARE + bullpen_factor * C.BULLPEN_SHARE
    )


# ---------------------------------------------------------------------------
# calculate_park_adjustment()
# ---------------------------------------------------------------------------
def calculate_park_adjustment(env: GameEnvironment) -> float:
    """Park run multiplier. park_factor 100 == neutral; >100 favors hitters.
    Dampened by PARK_SENSITIVITY because published park factors already bake in
    a full-season effect."""
    if env.park_factor is None:
        return 1.0
    relative = (env.park_factor - C.LEAGUE_AVERAGES["park_factor"]) / 100.0
    return _clamp(1.0 + C.PARK_SENSITIVITY * relative, C.PARK_CLAMP)


# ---------------------------------------------------------------------------
# calculate_weather_adjustment()
# ---------------------------------------------------------------------------
def calculate_weather_adjustment(env: GameEnvironment) -> float:
    """Weather run multiplier from temperature and wind. Warm air and wind
    blowing out help the ball carry; cold air and wind blowing in suppress
    scoring."""
    factor = 1.0
    if env.temperature_f is not None:
        delta = env.temperature_f - C.LEAGUE_AVERAGES["temperature_f"]
        factor *= 1.0 + C.WEATHER_TEMP_SENSITIVITY * delta
    if env.wind_speed_mph is not None and env.wind_direction is not None:
        sign = C.WIND_DIRECTION_SIGN.get(env.wind_direction.lower().strip(), 0.0)
        factor *= 1.0 + C.WEATHER_WIND_SENSITIVITY * sign * env.wind_speed_mph
    return _clamp(factor, C.WEATHER_CLAMP)


# ---------------------------------------------------------------------------
# calculate_lineup_adjustment()
# ---------------------------------------------------------------------------
def calculate_lineup_adjustment(key_bats_out: int) -> float:
    """Offense multiplier for missing key bats. Unconfirmed lineups do not
    move the point estimate (they lower confidence instead)."""
    factor = 1.0 - C.LINEUP_PER_KEY_BAT_OUT * max(0, key_bats_out)
    return _clamp(factor, C.LINEUP_CLAMP)


# ---------------------------------------------------------------------------
# calculate_projected_runs()
# ---------------------------------------------------------------------------
def calculate_projected_runs(
    team_name: str,
    offense: TeamOffense,
    opp_starter: StartingPitcher,
    opp_bullpen: Bullpen,
    env: GameEnvironment,
    key_bats_out: int,
) -> TeamProjection:
    """Project one team's runs and record each factor for explainability."""
    offense_factor = calculate_offense_score(offense)
    starter_factor = calculate_pitcher_adjustment(opp_starter)
    bullpen_factor = calculate_bullpen_adjustment(opp_bullpen)
    pitching_factor = _combine_pitching(starter_factor, bullpen_factor)
    park_factor = calculate_park_adjustment(env)
    weather_factor = calculate_weather_adjustment(env)
    lineup_factor = calculate_lineup_adjustment(key_bats_out)

    projected = (
        C.LEAGUE_AVG_RUNS_PER_TEAM
        * offense_factor
        * pitching_factor
        * park_factor
        * weather_factor
        * lineup_factor
    )

    factors = [
        FactorBreakdown("offense", offense_factor, _factor_note("offense", offense_factor)),
        FactorBreakdown("opp_starter", starter_factor, _factor_note("opp_starter", starter_factor)),
        FactorBreakdown("opp_bullpen", bullpen_factor, _factor_note("opp_bullpen", bullpen_factor)),
        FactorBreakdown("park", park_factor, _factor_note("park", park_factor)),
        FactorBreakdown("weather", weather_factor, _factor_note("weather", weather_factor)),
        FactorBreakdown("lineup", lineup_factor, _factor_note("lineup", lineup_factor)),
    ]
    return TeamProjection(team=team_name, projected_runs=round(projected, 2), factors=factors)


def _factor_note(name: str, value: float) -> str:
    pct = (value - 1.0) * 100.0
    direction = "raises" if pct >= 0 else "lowers"
    labels = {
        "offense": "Offense",
        "opp_starter": "Opposing starter",
        "opp_bullpen": "Opposing bullpen",
        "park": "Park",
        "weather": "Weather",
        "lineup": "Lineup availability",
    }
    if abs(pct) < 0.5:
        return f"{labels[name]} is roughly neutral."
    return f"{labels[name]} {direction} projected runs by {abs(pct):.0f}%."


# ---------------------------------------------------------------------------
# calculate_edge() / determine_lean()
# ---------------------------------------------------------------------------
def calculate_edge(projected_total: float, sportsbook_total: float) -> float:
    """Positive == model projects more runs than the book (over side)."""
    return round(projected_total - sportsbook_total, 2)


def determine_lean(edge: float) -> tuple[str, str]:
    """Map an edge (in runs) to a lean and a strength bucket."""
    magnitude = abs(edge)
    if magnitude < C.NO_BET_THRESHOLD:
        return "no_bet", "none"
    side = "over" if edge > 0 else "under"
    if magnitude >= C.VERY_STRONG_THRESHOLD:
        return side, "very_strong"
    if magnitude >= C.STRONG_THRESHOLD:
        return side, "strong"
    return side, "lean"


# ---------------------------------------------------------------------------
# Confidence & drivers
# ---------------------------------------------------------------------------
def _count_missing_fields(matchup: MatchupInput) -> int:
    missing = 0
    for obj in (
        matchup.home_offense,
        matchup.away_offense,
        matchup.home_starter,
        matchup.away_starter,
        matchup.home_bullpen,
        matchup.away_bullpen,
    ):
        for field_value in vars(obj).values():
            if field_value is None:
                missing += 1
    return missing


def calculate_confidence(matchup: MatchupInput) -> float:
    """0..1 score reflecting how complete and confirmed the inputs are. The
    point estimate is unaffected; this only tells the user how much to trust
    it."""
    confidence = 1.0
    confidence -= C.CONFIDENCE_MISSING_STAT_PENALTY * _count_missing_fields(matchup)
    env = matchup.environment
    if not env.home_lineup_confirmed:
        confidence -= C.CONFIDENCE_UNCONFIRMED_LINEUP_PENALTY
    if not env.away_lineup_confirmed:
        confidence -= C.CONFIDENCE_UNCONFIRMED_LINEUP_PENALTY
    if env.temperature_f is None and env.wind_speed_mph is None:
        confidence -= C.CONFIDENCE_NO_WEATHER_PENALTY
    return round(max(0.0, min(1.0, confidence)), 2)


def _build_drivers(
    home: TeamProjection, away: TeamProjection, lean: str
) -> list[StatDriver]:
    """Rank the factors that pushed hardest toward the lean direction so the
    UI/AI can show 'why'. Impact is approximated as the run change each factor
    contributed relative to neutral."""
    drivers: list[StatDriver] = []
    for proj in (home, away):
        for f in proj.factors:
            # Run impact ~ projected_runs * (1 - 1/factor). Small but signed.
            if abs(f.value - 1.0) < 0.005:
                continue
            impact = proj.projected_runs * (f.value - 1.0) / f.value
            direction = "over" if impact > 0 else "under"
            label = f"{proj.team}: {f.note}"
            drivers.append(StatDriver(label=label, impact=round(impact, 2), direction=direction))

    # Sort by absolute impact, strongest first; prefer drivers that agree with
    # the overall lean at the top.
    drivers.sort(key=lambda d: (d.direction != lean, -abs(d.impact)))
    return drivers[:5]


def _build_explanation(result_parts: dict) -> str:
    lean = result_parts["lean"]
    edge = result_parts["edge"]
    proj = result_parts["projected_total"]
    book = result_parts["sportsbook_total"]
    strength = result_parts["edge_strength"]
    top = result_parts["drivers"][:3]

    if lean == "no_bet":
        return (
            f"No bet. The model projects {proj} runs versus a sportsbook total "
            f"of {book} ({edge:+} runs). The edge is too small to be meaningful, "
            f"so the disciplined play is to pass."
        )

    strength_word = {
        "lean": "a modest",
        "strong": "a strong",
        "very_strong": "a very strong",
    }.get(strength, "a")
    reasons = "; ".join(d.label for d in top) if top else "the blended factors"
    return (
        f"{lean.capitalize()} lean ({strength_word} edge of {edge:+} runs). The "
        f"model projects {proj} runs versus the sportsbook total of {book}. "
        f"Main drivers: {reasons}. Risk still exists -- even strong projections "
        f"lose, so size any bet with bankroll discipline."
    )


# ---------------------------------------------------------------------------
# Top-level entry point
# ---------------------------------------------------------------------------
def project_matchup(matchup: MatchupInput) -> ProjectionResult:
    """Run the full projection for one matchup and return an explainable
    result."""
    env = matchup.environment

    home_proj = calculate_projected_runs(
        team_name=matchup.home_team,
        offense=matchup.home_offense,
        opp_starter=matchup.away_starter,
        opp_bullpen=matchup.away_bullpen,
        env=env,
        key_bats_out=env.home_key_bats_out,
    )
    away_proj = calculate_projected_runs(
        team_name=matchup.away_team,
        offense=matchup.away_offense,
        opp_starter=matchup.home_starter,
        opp_bullpen=matchup.home_bullpen,
        env=env,
        key_bats_out=env.away_key_bats_out,
    )

    projected_total = round(home_proj.projected_runs + away_proj.projected_runs, 2)
    edge = calculate_edge(projected_total, matchup.sportsbook_total)
    lean, strength = determine_lean(edge)
    confidence = calculate_confidence(matchup)
    drivers = _build_drivers(home_proj, away_proj, lean)

    parts = {
        "lean": lean,
        "edge": edge,
        "edge_strength": strength,
        "projected_total": projected_total,
        "sportsbook_total": matchup.sportsbook_total,
        "drivers": drivers,
    }
    explanation = _build_explanation(parts)

    return ProjectionResult(
        home_team=matchup.home_team,
        away_team=matchup.away_team,
        home_projection=home_proj,
        away_projection=away_proj,
        projected_total=projected_total,
        sportsbook_total=matchup.sportsbook_total,
        edge=edge,
        lean=lean,
        edge_strength=strength,
        confidence=confidence,
        drivers=drivers,
        explanation=explanation,
    )
