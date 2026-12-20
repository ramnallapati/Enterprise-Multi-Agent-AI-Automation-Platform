
from uuid import UUID
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.encoders import jsonable_encoder

from src.api.dependencies.auth import get_current_user
from src.approvals.models import ApprovalDecision

from src.schemas.hitl import (
    ApprovalDecisionInput,
    ApprovalModificationInput,
    QAReviewSubmission,
)

from src.services.hitl_workflow_service import (
    HITLWorkflowService,
    hitl_workflow_service,
)


router = APIRouter(
    prefix="/approvals",
    tags=["Human-in-the-Loop Approvals"],
)


def get_hitl_service() -> HITLWorkflowService:
    return hitl_workflow_service


def serialize(value: Any) -> Any:
    if hasattr(value, "model_dump"):
        return jsonable_encoder(value.model_dump())
    return jsonable_encoder(value)


def get_user_identity(current_user: Any) -> tuple[UUID, UUID]:
    user_id = getattr(current_user, "id", None)
    tenant_id = getattr(current_user, "tenant_id", None)

    if user_id is None or tenant_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authenticated user has no user or tenant identity",
        )

    return UUID(str(user_id)), UUID(str(tenant_id))


@router.post(
    "/review",
    status_code=status.HTTP_201_CREATED,
)
async def submit_for_human_review(
    payload: QAReviewSubmission,
    current_user=Depends(get_current_user),
    service: HITLWorkflowService = Depends(get_hitl_service),
):
    user_id, tenant_id = get_user_identity(current_user)

    try:
        qa_result, approval = await service.submit_for_review(
            tenant_id=tenant_id,
            requested_by=user_id,
            submission=payload,
        )

        return {
            "message": (
                "Human approval required"
                if approval is not None
                else "QA evaluation completed; human approval not required"
            ),
            "qa_evaluation": serialize(qa_result),
            "approval_request": (
                serialize(approval)
                if approval is not None
                else None
            ),
        }

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc


@router.get("/")
async def list_approval_requests(
    workflow_id: UUID | None = None,
    approval_status: str | None = Query(
        default=None,
        alias="status",
    ),
    limit: int = Query(default=100, ge=1, le=500),
    current_user=Depends(get_current_user),
    service: HITLWorkflowService = Depends(get_hitl_service),
):
    user_id, tenant_id = get_user_identity(current_user)

    approvals = await service.list_approvals(
        tenant_id=tenant_id,
        workflow_id=workflow_id,
        status=approval_status,
        approver_id=user_id,
        limit=limit,
    )

    return {
        "count": len(approvals),
        "items": [serialize(item) for item in approvals],
    }


@router.get("/{approval_id}")
async def get_approval_request(
    approval_id: UUID,
    current_user=Depends(get_current_user),
    service: HITLWorkflowService = Depends(get_hitl_service),
):
    _, tenant_id = get_user_identity(current_user)

    try:
        approval = await service.get_approval(
            approval_id,
            tenant_id,
        )
        return serialize(approval)

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Approval request not found",
        ) from exc


@router.post("/{approval_id}/decision")
async def decide_approval(
    approval_id: UUID,
    payload: ApprovalDecisionInput,
    current_user=Depends(get_current_user),
    service: HITLWorkflowService = Depends(get_hitl_service),
):
    user_id, tenant_id = get_user_identity(current_user)

    decision = (
        ApprovalDecision.APPROVE
        if payload.decision == "approve"
        else ApprovalDecision.REJECT
    )

    try:
        approval = await service.decide(
            approval_id=approval_id,
            tenant_id=tenant_id,
            approver_id=user_id,
            decision=decision,
            rejection_reason=payload.rejection_reason,
        )

        return {
            "message": "Approval decision recorded",
            "approval": serialize(approval),
        }

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


@router.post(
    "/{approval_id}/modify",
    status_code=status.HTTP_201_CREATED,
)
async def modify_approval_request(
    approval_id: UUID,
    payload: ApprovalModificationInput,
    current_user=Depends(get_current_user),
    service: HITLWorkflowService = Depends(get_hitl_service),
):
    user_id, tenant_id = get_user_identity(current_user)

    try:
        replacement = await service.modify_request(
            approval_id=approval_id,
            tenant_id=tenant_id,
            requested_by=user_id,
            action_description=payload.action_description,
            action_payload=payload.action_payload,
            reason=payload.reason,
        )

        return {
            "message": "Replacement approval request created",
            "approval": serialize(replacement),
        }

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


@router.get("/{approval_id}/history")
async def get_approval_history(
    approval_id: UUID,
    current_user=Depends(get_current_user),
    service: HITLWorkflowService = Depends(get_hitl_service),
):
    _, tenant_id = get_user_identity(current_user)

    try:
        history = await service.get_history(
            approval_id,
            tenant_id,
        )

        return {
            "approval_id": str(approval_id),
            "history": [serialize(item) for item in history],
        }

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Approval history not found",
        ) from exc


@router.post("/{approval_id}/resume")
async def resume_approved_workflow(
    approval_id: UUID,
    current_user=Depends(get_current_user),
    service: HITLWorkflowService = Depends(get_hitl_service),
):
    _, tenant_id = get_user_identity(current_user)

    try:
        result = await service.resume_approved_work(
            approval_id,
            tenant_id,
        )

        return {
            "message": "Approved workflow execution completed",
            "approval_id": str(approval_id),
            "execution_result": serialize(result),
        }

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
