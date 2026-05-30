"""
AI assistant layer.

IMPORTANT (per the Betgistics spec): the assistant does NOT make predictions.
The projection engine is the prediction system. This layer only *explains* the
engine's output in plain language and answers questions about it.

If an OpenAI API key is configured, we ask the LLM to rephrase/expand the
engine's result under a strict, responsible-betting system prompt. If no key is
present, we fall back to a fully transparent rule-based explanation so the
feature always works.
"""

from __future__ import annotations

from ..config import settings
from ..schemas import ProjectionResponse

SYSTEM_PROMPT = (
    "You are the Betgistics analytics assistant. You do NOT predict games and "
    "you never guarantee outcomes. A separate statistical formula already "
    "produced the projection; your only job is to explain it clearly and "
    "responsibly. Use language like 'projected lean', 'possible edge', 'model "
    "projection', and 'no bet'. Always remind the user that risk still exists "
    "and to use bankroll discipline. Be concise, neutral, and educational. "
    "Never use words like 'lock', 'guaranteed', or 'risk-free'."
)


def _facts_block(p: ProjectionResponse) -> str:
    drivers = "\n".join(f"  - {d.label} ({d.impact:+} runs)" for d in p.drivers[:5])
    return (
        f"Matchup: {p.away_team} @ {p.home_team}\n"
        f"Model projected total: {p.projected_total} runs\n"
        f"Sportsbook total: {p.sportsbook_total} runs\n"
        f"Edge: {p.edge:+} runs\n"
        f"Lean: {p.lean} (strength: {p.edge_strength})\n"
        f"Confidence: {p.confidence}\n"
        f"Top drivers:\n{drivers}\n"
        f"Engine summary: {p.explanation}"
    )


def rule_based_explanation(p: ProjectionResponse, question: str | None) -> str:
    """Transparent fallback that never calls an external service."""
    lines = [p.explanation]
    if p.lean != "no_bet":
        lines.append(
            f"In plain terms: the model thinks this game scores {abs(p.edge)} "
            f"run(s) {'more' if p.lean == 'over' else 'fewer'} than the book's "
            f"{p.sportsbook_total}. That is why it leans {p.lean}."
        )
    if p.confidence < 0.7:
        lines.append(
            "Heads up: data confidence is on the lower side, so the edge is "
            "softer than the number alone suggests."
        )
    if question:
        lines.append(
            "Note: detailed Q&A about this projection needs the AI key "
            "configured. Here is the model's reasoning above to answer your "
            f"question: “{question}”."
        )
    lines.append("Risk still exists -- size any bet with bankroll discipline.")
    return " ".join(lines)


def explain_projection(p: ProjectionResponse, question: str | None = None) -> tuple[str, str]:
    """Return (answer, source). source is 'llm' or 'rule_based'."""
    if not settings.OPENAI_API_KEY:
        return rule_based_explanation(p, question), "rule_based"

    try:
        # Imported lazily so the package is optional for the MVP.
        from openai import OpenAI

        client = OpenAI(api_key=settings.OPENAI_API_KEY)
        user_content = _facts_block(p)
        if question:
            user_content += f"\n\nUser question: {question}"

        completion = client.chat.completions.create(
            model=settings.OPENAI_MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_content},
            ],
            temperature=0.4,
            max_tokens=350,
        )
        return completion.choices[0].message.content.strip(), "llm"
    except Exception:
        # Any failure (no package, network, quota) degrades gracefully.
        return rule_based_explanation(p, question), "rule_based"
