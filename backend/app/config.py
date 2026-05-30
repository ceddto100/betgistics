"""Application settings, loaded from environment with sensible MVP defaults."""

from __future__ import annotations

import os


class Settings:
    # SQLite by default so the MVP runs with zero external services. Point
    # DATABASE_URL at PostgreSQL (Supabase / Neon / Railway) in production.
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./betgistics.db")

    # Optional LLM key for the AI assistant layer. If unset, the assistant
    # gracefully falls back to a transparent rule-based explanation.
    OPENAI_API_KEY: str | None = os.getenv("OPENAI_API_KEY")
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

    # CORS origins for the Next.js frontend.
    CORS_ORIGINS: list[str] = os.getenv(
        "CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000"
    ).split(",")


settings = Settings()
