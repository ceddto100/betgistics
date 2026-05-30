"""End-to-end API tests using FastAPI's TestClient against an in-memory flow.

Uses a temporary SQLite file so bet/bankroll persistence is exercised for real.
"""

import os
import tempfile

import pytest


@pytest.fixture()
def client():
    # Point the app at a throwaway database before importing it.
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp.close()
    os.environ["DATABASE_URL"] = f"sqlite:///{tmp.name}"

    # Fresh import so settings pick up the env var.
    import importlib

    from app import config, database, models
    importlib.reload(config)
    importlib.reload(database)
    importlib.reload(models)
    from app import main
    importlib.reload(main)

    from fastapi.testclient import TestClient

    with TestClient(main.app) as c:
        yield c

    os.unlink(tmp.name)


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_mlb_projection_endpoint(client):
    payload = {
        "home_team": "Rockies",
        "away_team": "Reds",
        "sportsbook_total": 8.0,
        "home_starter": {"era": 6.2, "fip": 6.0, "whip": 1.65, "k_pct": 14, "bb_pct": 12, "hr_per_9": 2.2},
        "away_starter": {"era": 6.0, "fip": 5.9, "whip": 1.6, "k_pct": 15, "bb_pct": 11, "hr_per_9": 2.0},
        "environment": {"park_factor": 115, "temperature_f": 92, "wind_speed_mph": 14, "wind_direction": "out"},
    }
    r = client.post("/api/projections/mlb", json=payload)
    assert r.status_code == 200
    body = r.json()
    assert body["lean"] == "over"
    assert body["projected_total"] > body["sportsbook_total"]
    assert body["drivers"]
    assert body["explanation"]


def test_explain_endpoint_falls_back_without_key(client):
    proj = client.post(
        "/api/projections/mlb",
        json={"home_team": "A", "away_team": "B", "sportsbook_total": 9.0},
    ).json()
    r = client.post("/api/projections/explain", json={"projection": proj})
    assert r.status_code == 200
    assert r.json()["source"] == "rule_based"
    assert r.json()["answer"]


def test_bet_lifecycle_and_performance(client):
    # Set a bankroll first.
    client.put("/api/bankroll", json={"starting_bankroll": 1000, "current_bankroll": 1000})

    create = client.post(
        "/api/bets",
        json={
            "teams": "Reds @ Rockies",
            "bet_type": "over",
            "pick": "Over 8.0",
            "odds": -110,
            "stake": 50,
            "units": 1,
        },
    )
    assert create.status_code == 201
    bet_id = create.json()["id"]
    assert create.json()["result"] == "pending"

    # Settle as a win.
    upd = client.patch(f"/api/bets/{bet_id}", json={"result": "win"})
    assert upd.status_code == 200
    assert upd.json()["profit_loss"] == pytest.approx(45.45, abs=0.1)

    # Bankroll should reflect the win.
    bank = client.get("/api/bankroll").json()
    assert bank["current_bankroll"] == pytest.approx(1045.45, abs=0.1)

    perf = client.get("/api/bets/performance").json()
    assert perf["wins"] == 1
    assert perf["win_rate"] == 100.0
    assert perf["roi"] > 0


def test_stake_recommendation_respects_no_bet(client):
    client.put("/api/bankroll", json={"starting_bankroll": 1000, "current_bankroll": 1000, "unit_percent": 1})
    r = client.get("/api/bankroll/recommend", params={"edge_strength": "none", "confidence": 1.0})
    assert r.status_code == 200
    assert r.json()["recommended_stake"] == 0.0
    assert any("no bet" in w.lower() for w in r.json()["warnings"])
