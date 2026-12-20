
"""API routes for LangGraph-based workflow orchestration."""

from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, status

from src.api.dependencies.auth import get_current_user
from src.schemas.langgraph_orchestration import (
    LangGraphWorkflowRequest,
    LangGraphWorkflowResponse,
    LangGraphWorkflowStatusResponse,
)
from src.services.langgraph_checkpoint_service import (
    LangGraphCheckpointService,
)


router = APIRouter(
    prefix="/langgraph-orchestration",
    tags=["LangGraph Workflow Orchestration"],
)


langgraph_checkpoint_service = LangGraphCheckpointService()


def get_langgraph_checkpoint_service() -> LangGraphCheckpointService:
    """Return the LangGraph checkpoint service."""

    return langgraph_checkpoint_service


@router.post(
    "/execute",
    response_model=LangGraphWorkflowResponse,
    status_code=status.HTTP_201_CREATED,
)
async def execute_langgraph_workflow(
    request: LangGraphWorkflowRequest,
    current_user=Depends(get_current_user),
    service: LangGraphCheckpointService = Depends(
        get_langgraph_checkpoint_service
    ),
):
    """
    Start a new LangGraph workflow.

    The tenant and user identities are obtained from the
    authenticated session.
    """

    if not request.task.strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Workflow task cannot be empty.",
        )

    thread_id = str(uuid4())

    try:
        result = await service.execute(
            task=request.task.strip(),
            tenant_id=str(current_user.tenant_id),
            user_id=str(current_user.id),
            thread_id=thread_id,
            max_parallel_steps=request.max_parallel_steps,
        )

        return LangGraphWorkflowResponse(
            workflow_id=UUID(str(result["workflow_id"])),
            tenant_id=UUID(str(current_user.tenant_id)),
            user_id=UUID(str(current_user.id)),
            task=request.task.strip(),
            status=result.get("status", "failed"),
            total_steps=len(result.get("steps", [])),
            completed_steps=len(
                result.get("completed_step_ids", [])
            ),
            current_step_index=result.get(
                "current_step_index",
                0,
            ),
            shared_outputs=result.get(
                "shared_outputs",
                {},
            ),
            step_results=result.get(
                "step_results",
                [],
            ),
            final_output=result.get("final_output"),
            error=result.get("error"),
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    except Exception as exc:
        # Keep internal implementation details out of API responses.
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="LangGraph workflow execution failed.",
        ) from exc


@router.get(
    "/{thread_id}",
    response_model=LangGraphWorkflowStatusResponse,
    status_code=status.HTTP_200_OK,
)
async def get_langgraph_workflow_status(
    thread_id: UUID,
    current_user=Depends(get_current_user),
    service: LangGraphCheckpointService = Depends(
        get_langgraph_checkpoint_service
    ),
):
    """
    Retrieve the latest checkpoint for an owned workflow.

    A user can only inspect workflows belonging to their
    own tenant and user account.
    """

    try:
        snapshot = await service.get_state(
            thread_id=str(thread_id),
        )

        if snapshot is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Workflow checkpoint was not found.",
            )

        checkpoint = snapshot.get("checkpoint", {})
        channel_values = checkpoint.get(
            "channel_values",
            {},
        )

        saved_tenant_id = channel_values.get("tenant_id")
        saved_user_id = channel_values.get("user_id")

        if (
            str(saved_tenant_id) != str(current_user.tenant_id)
            or str(saved_user_id) != str(current_user.id)
        ):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Workflow checkpoint was not found.",
            )

        return LangGraphWorkflowStatusResponse(
            workflow_id=thread_id,
            status=channel_values.get(
                "status",
                "unknown",
            ),
            current_step_index=channel_values.get(
                "current_step_index",
                0,
            ),
            completed_step_ids=channel_values.get(
                "completed_step_ids",
                [],
            ),
            total_steps=len(
                channel_values.get("steps", [])
            ),
            error=channel_values.get("error"),
        )

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to retrieve LangGraph workflow status.",
        ) from exc
