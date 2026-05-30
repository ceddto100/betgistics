"""Translate validated API request models into pure engine dataclasses and
engine results back into response models."""

from __future__ import annotations

from ..projection import types as T
from ..projection.types import ProjectionResult
from .. import schemas


def request_to_matchup(req: schemas.MatchupRequest) -> T.MatchupInput:
    return T.MatchupInput(
        home_team=req.home_team,
        away_team=req.away_team,
        sportsbook_total=req.sportsbook_total,
        home_offense=T.TeamOffense(**req.home_offense.model_dump()),
        away_offense=T.TeamOffense(**req.away_offense.model_dump()),
        home_starter=T.StartingPitcher(**req.home_starter.model_dump()),
        away_starter=T.StartingPitcher(**req.away_starter.model_dump()),
        home_bullpen=T.Bullpen(**req.home_bullpen.model_dump()),
        away_bullpen=T.Bullpen(**req.away_bullpen.model_dump()),
        environment=T.GameEnvironment(**req.environment.model_dump()),
    )


def result_to_response(result: ProjectionResult) -> schemas.ProjectionResponse:
    def team(p: T.TeamProjection) -> schemas.TeamProjectionOut:
        return schemas.TeamProjectionOut(
            team=p.team,
            projected_runs=p.projected_runs,
            factors=[schemas.FactorOut(name=f.name, value=round(f.value, 4), note=f.note) for f in p.factors],
        )

    return schemas.ProjectionResponse(
        home_team=result.home_team,
        away_team=result.away_team,
        home_projection=team(result.home_projection),
        away_projection=team(result.away_projection),
        projected_total=result.projected_total,
        sportsbook_total=result.sportsbook_total,
        edge=result.edge,
        lean=result.lean,
        edge_strength=result.edge_strength,
        confidence=result.confidence,
        drivers=[schemas.DriverOut(label=d.label, impact=d.impact, direction=d.direction) for d in result.drivers],
        explanation=result.explanation,
    )
