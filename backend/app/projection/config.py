"""
Tunable configuration for the MLB over/under projection engine.

Everything that influences the formula lives here so the model stays
transparent and adjustable. No magic numbers are buried inside the
calculation functions -- they all reference these constants. This makes the
model easy to tune by hand today and easy to fit/backtest against historical
results later.

All multiplier-based factors are centered on 1.0 (1.0 == league-average, no
effect). A factor > 1.0 pushes a team's projected runs up; < 1.0 pushes it
down. Every factor is clamped so that no single category can run away with the
projection.
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# League baselines (modern MLB, regular season). These are the "average team
# in an average environment" anchors that every adjustment moves away from.
# ---------------------------------------------------------------------------
LEAGUE_AVG_RUNS_PER_TEAM = 4.50  # runs per team per 9 innings

LEAGUE_AVERAGES = {
    # Offense
    "runs_per_game": 4.50,
    "wrc_plus": 100.0,   # already normalized so 100 == league average
    "woba": 0.320,
    "iso": 0.160,
    "offense_k_pct": 22.5,   # batters striking out (higher == worse offense)
    "offense_bb_pct": 8.5,   # batters walking (higher == better offense)
    # Starting pitching
    "era": 4.20,
    "fip": 4.20,
    "whip": 1.30,
    "pitcher_k_pct": 22.5,   # pitcher strikeouts (higher == better pitcher)
    "pitcher_bb_pct": 8.5,   # pitcher walks (higher == worse pitcher)
    "hr_per_9": 1.25,
    # Bullpen
    "bullpen_era": 4.10,
    "bullpen_fip": 4.10,
    "bullpen_whip": 1.30,
    # Environment
    "park_factor": 100.0,    # 100 == neutral, >100 favors hitters
    "temperature_f": 72.0,
}

# ---------------------------------------------------------------------------
# Category weights. Within each category the stat weights sum to 1.0 so the
# category produces a single, well-behaved blended multiplier.
# ---------------------------------------------------------------------------

# How much each offensive stat contributes to the blended offense multiplier.
OFFENSE_WEIGHTS = {
    "runs_per_game": 0.30,
    "wrc_plus": 0.30,
    "woba": 0.20,
    "iso": 0.10,
    "offense_k_pct": 0.05,
    "offense_bb_pct": 0.05,
}

# How much each starter stat contributes to the blended starter multiplier.
STARTER_WEIGHTS = {
    "era": 0.20,
    "fip": 0.30,   # FIP is more predictive than ERA, so it carries more weight
    "whip": 0.20,
    "pitcher_k_pct": 0.15,
    "pitcher_bb_pct": 0.07,
    "hr_per_9": 0.08,
}

# How much each bullpen stat contributes to the blended bullpen multiplier.
BULLPEN_WEIGHTS = {
    "bullpen_era": 0.30,
    "bullpen_fip": 0.35,
    "bullpen_whip": 0.35,
}

# A starter throws ~2/3 of a game, the bullpen ~1/3. We blend their
# run-prevention multipliers with these shares.
STARTER_SHARE = 0.65
BULLPEN_SHARE = 0.35

# ---------------------------------------------------------------------------
# Sensitivities. These control how aggressively a stat's deviation from league
# average moves its multiplier. Higher == more sensitive. Kept modest so the
# model is stable and no category dominates.
# ---------------------------------------------------------------------------
OFFENSE_SENSITIVITY = 0.60
PITCHING_SENSITIVITY = 0.55
PARK_SENSITIVITY = 0.50      # park factors are published "for both teams"
WEATHER_TEMP_SENSITIVITY = 0.0025   # per degree F away from baseline
WEATHER_WIND_SENSITIVITY = 0.006    # per mph, signed by wind direction

# Per-factor clamps so one input can never overwhelm the projection.
FACTOR_CLAMP = (0.70, 1.35)
OFFENSE_CLAMP = (0.70, 1.40)
PITCHING_CLAMP = (0.72, 1.35)
PARK_CLAMP = (0.85, 1.18)
WEATHER_CLAMP = (0.88, 1.15)
LINEUP_CLAMP = (0.85, 1.05)

# ---------------------------------------------------------------------------
# Wind handling. Direction is interpreted relative to the field: balls carry
# OUT (more runs) or blow IN (fewer runs). "crosswind"/"none" are neutral.
# The multiplier scales with wind speed and the direction sign.
# ---------------------------------------------------------------------------
WIND_DIRECTION_SIGN = {
    "out": 1.0,
    "in": -1.0,
    "cross": 0.0,
    "crosswind": 0.0,
    "none": 0.0,
    "calm": 0.0,
}

# ---------------------------------------------------------------------------
# Lineup adjustments. Unconfirmed lineups add uncertainty (handled in
# confidence), and a missing middle-of-order bat slightly suppresses offense.
# ---------------------------------------------------------------------------
LINEUP_UNCONFIRMED_FACTOR = 1.0   # no point estimate change, only confidence
LINEUP_PER_KEY_BAT_OUT = 0.03     # ~3% offense reduction per key bat missing

# ---------------------------------------------------------------------------
# Lean / edge thresholds (in projected runs vs. the sportsbook total).
# ---------------------------------------------------------------------------
NO_BET_THRESHOLD = 0.5    # |edge| below this == no bet, edge too small
LEAN_THRESHOLD = 0.5      # |edge| at/above this starts a lean
STRONG_THRESHOLD = 1.0    # |edge| at/above this == strong lean
VERY_STRONG_THRESHOLD = 1.75

# Confidence penalties for missing / unconfirmed data (0-1 scale).
CONFIDENCE_MISSING_STAT_PENALTY = 0.04   # per missing stat field
CONFIDENCE_UNCONFIRMED_LINEUP_PENALTY = 0.10
CONFIDENCE_NO_WEATHER_PENALTY = 0.05
