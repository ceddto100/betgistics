# Betgistics

**Calculated, not guessed.** Betgistics is a stat-based sports projection and
betting-intelligence platform. A transparent, weighted **formula** makes the
projections; an **AI assistant** only explains them. It never promises
guaranteed wins — the goal is disciplined, data-driven decisions.

This repository contains the MVP: an **MLB over/under calculator**, a **bet
tracker**, a **bankroll manager**, and an **AI explanation layer**.

```
betgistics/
├── backend/     FastAPI + the projection engine (the core of the product)
└── frontend/    Next.js + React + TypeScript + Tailwind UI
```

## How it works (three layers)

1. **Stats layer** — you enter team offense, starting pitching, bullpen, park,
   and weather. Missing fields fall back to league average and lower the
   confidence score instead of breaking.
2. **Formula layer** — a modular, weighted, *clamped* model projects each
   team's runs and the game total, then compares it to the sportsbook line to
   produce an over lean, under lean, or no-bet, with an edge strength.
3. **AI assistant layer** — explains the formula's output in plain language.
   It does **not** predict games. Works with an OpenAI key, or falls back to a
   transparent rule-based explanation.

## The projection model (transparent, not a black box)

Every team starts at the league-average runs baseline and is adjusted by a
chain of multipliers, each centered on `1.0` and individually clamped so no
single stat can run away with the projection:

```
team_runs = LEAGUE_BASELINE
          × offense_factor            # blended from RPG, wRC+, wOBA, ISO, K%, BB%
          × opposing_pitching_factor  # starter (65%) blended with bullpen (35%)
          × park_factor               # 100 = neutral
          × weather_factor            # temperature + wind direction/speed
          × lineup_factor             # missing key bats

projected_total = home_runs + away_runs
edge            = projected_total − sportsbook_total
lean            = over / under / no_bet   (|edge| < 0.5 ⇒ no bet)
```

The math lives in small, named, unit-tested functions
(`calculate_offense_score`, `calculate_pitcher_adjustment`,
`calculate_bullpen_adjustment`, `calculate_park_adjustment`,
`calculate_weather_adjustment`, `calculate_lineup_adjustment`,
`calculate_projected_runs`, `calculate_edge`, `determine_lean`). Every weight,
sensitivity, clamp, and threshold is a named constant in
[`backend/app/projection/config.py`](backend/app/projection/config.py) so the
model is easy to tune by hand today and to fit/backtest against history later.

## Quick start

### Backend (FastAPI)

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # optional; SQLite + rule-based AI work with no edits
uvicorn app.main:app --reload   # http://localhost:8000  (docs at /docs)
pytest                          # 21 tests: engine, betting math, API
```

The API defaults to SQLite (zero setup). Point `DATABASE_URL` at PostgreSQL
(Supabase / Neon / Railway) for production. Set `OPENAI_API_KEY` to enable the
LLM-backed assistant; without it the rule-based explainer is used.

### Frontend (Next.js)

```bash
cd frontend
npm install
cp .env.example .env.local       # NEXT_PUBLIC_API_URL=http://localhost:8000
npm run dev                      # http://localhost:3000
```

Open **MLB Calculator** and click **Load sample** to see a worked projection.

## API surface

| Method | Path | Purpose |
| ------ | ---- | ------- |
| `POST` | `/api/projections/mlb` | Run the over/under projection for a matchup |
| `POST` | `/api/projections/explain` | AI/rule-based explanation of a projection |
| `GET/POST/PATCH/DELETE` | `/api/bets` | Log, list, settle, and delete bets |
| `GET` | `/api/bets/performance` | Win rate, ROI, units, best sports/bet types |
| `GET/PUT` | `/api/bankroll` | Bankroll state and settings |
| `GET` | `/api/bankroll/recommend` | Responsible stake size for an edge |

## Responsible-betting stance

Betgistics deliberately avoids "lock", "guaranteed", and "risk-free" language.
It surfaces *projected leans* and *possible edges*, marks weak edges as
**no-bet**, enforces unit sizing, daily risk caps, stop-loss and profit-goal
limits, and always reminds the user that risk still exists.

## Roadmap

- Pull stats automatically instead of manual entry
- Backtesting harness to tune the weights against historical totals
- Additional sports (NBA, NFL, NHL) — each with its own formula
- Multi-user accounts (the data model already carries a `user_id`)
