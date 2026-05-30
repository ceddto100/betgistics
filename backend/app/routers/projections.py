"""Projection endpoints -- the core MLB over/under calculator."""

from __future__ import annotations

from fastapi import APIRouter

from .. import schemas
from ..projection import project_matchup
from ..services import mapping
from ..services.ai_assistant import explain_projection

router = APIRouter(prefix="/api/projections", tags=["projections"])


@router.post("/mlb", response_model=schemas.ProjectionResponse)
def project_mlb(request: schemas.MatchupRequest) -> schemas.ProjectionResponse:
    """Run the MLB over/under projection for a single matchup and return a
    fully explainable result (projected total, edge, lean, drivers)."""
    matchup = mapping.request_to_matchup(request)
    result = project_matchup(matchup)
    return mapping.result_to_response(result)


@router.post("/explain", response_model=schemas.ExplainResponse)
def explain(request: schemas.ExplainRequest) -> schemas.ExplainResponse:
    """Have the AI assistant layer explain an existing projection in plain
    language. Falls back to a transparent rule-based explanation when no LLM
    key is configured."""
    answer, source = explain_projection(request.projection, request.question)
    return schemas.ExplainResponse(answer=answer, source=source)
