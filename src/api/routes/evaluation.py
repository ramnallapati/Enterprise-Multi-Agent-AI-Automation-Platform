"""REST API endpoints for platform evaluation."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status

from src.api.dependencies.auth import get_current_user
from src.evaluation.evaluation_service import EvaluationService
from src.evaluation.models import EvaluationCategory
from src.schemas.evaluation import (
    AgentEvaluationRequest,
    EvaluationListResponse,
    EvaluationResponse,
    EvaluationSummaryResponse,
    WorkflowEvaluationRequest,
)

router = APIRouter(
    prefix="/evaluation",
    tags=["Evaluation"],
    dependencies=[Depends(get_current_user)],
)

evaluation_service = EvaluationService()


@router.post(
    "/agents",
    response_model=EvaluationResponse,
    status_code=status.HTTP_201_CREATED,
)
def evaluate_agent(
    request: AgentEvaluationRequest,
) -> EvaluationResponse:
    try:
        result = evaluation_service.evaluate_agent(
            **request.model_dump()
        )
        return EvaluationResponse(result=result)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc


@router.post(
    "/workflows",
    response_model=EvaluationResponse,
    status_code=status.HTTP_201_CREATED,
)
def evaluate_workflow(
    request: WorkflowEvaluationRequest,
) -> EvaluationResponse:
    try:
        result = evaluation_service.evaluate_workflow(
            **request.model_dump()
        )
        return EvaluationResponse(result=result)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc


@router.get(
    "/results",
    response_model=EvaluationListResponse,
)
def list_evaluations(
    category: EvaluationCategory | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=1000),
) -> EvaluationListResponse:
    results = evaluation_service.list_results(
        category=category,
        limit=limit,
    )
    return EvaluationListResponse(
        results=results,
        total_returned=len(results),
    )


@router.get(
    "/results/{evaluation_id}",
    response_model=EvaluationResponse,
)
def get_evaluation(
    evaluation_id: str,
) -> EvaluationResponse:
    result = evaluation_service.get_result(evaluation_id)

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Evaluation result not found.",
        )

    return EvaluationResponse(result=result)


@router.get(
    "/summary",
    response_model=EvaluationSummaryResponse,
)
def get_evaluation_summary(
    category: EvaluationCategory | None = Query(default=None),
) -> EvaluationSummaryResponse:
    summary = evaluation_service.get_summary(category=category)
    return EvaluationSummaryResponse(summary=summary)