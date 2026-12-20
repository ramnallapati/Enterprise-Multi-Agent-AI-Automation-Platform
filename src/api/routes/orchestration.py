
from fastapi import APIRouter, Depends, HTTPException, status

from src.api.dependencies.auth import get_current_user
from src.orchestration.exceptions import (
    OrchestrationError,
    WorkflowValidationError,
)
from src.schemas.orchestration import (
    WorkflowExecutionRequest,
    WorkflowExecutionResponse,
)
from src.services.orchestration_service import OrchestrationService

router = APIRouter(
    prefix="/orchestration",
    tags=["Multi-Agent Orchestration"],
)

orchestration_service = OrchestrationService()


@router.post(
    "/execute",
    response_model=WorkflowExecutionResponse,
    status_code=status.HTTP_200_OK,
)
async def execute_workflow(
    request: WorkflowExecutionRequest,
    current_user=Depends(get_current_user),
):
    try:
        result = await orchestration_service.execute(
            task=request.task,
            tenant_id=str(current_user.tenant_id),
            user_id=str(current_user.id),
            steps=request.steps,
            max_parallel_steps=request.max_parallel_steps,
        )

        return WorkflowExecutionResponse(
            workflow_id=result.workflow_id,
            task=result.original_task,
            status=result.status,
            steps=result.records,
            shared_outputs=result.shared_outputs,
            error=result.error,
        )

    except WorkflowValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    except OrchestrationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    except Exception as exc:
        # Do not expose internal exception details to API clients.
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Workflow execution failed.",
        ) from exc
