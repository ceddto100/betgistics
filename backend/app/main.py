"""Betgistics FastAPI application entry point."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .database import init_db
from .routers import bankroll, bets, projections


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Betgistics API",
    description=(
        "Stat-based sports projection and betting intelligence. The projection "
        "engine (math) makes the calls; the AI layer only explains them. "
        "Betgistics never promises guaranteed wins."
    ),
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(projections.router)
app.include_router(bets.router)
app.include_router(bankroll.router)


@app.get("/health", tags=["meta"])
def health() -> dict:
    return {"status": "ok", "service": "betgistics-api", "version": "0.1.0"}
