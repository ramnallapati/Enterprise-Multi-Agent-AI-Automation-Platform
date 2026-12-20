"""Agent registry and execution API."""

from fastapi import APIRouter, Depends, HTTPException, Query, status

from src.agents.exceptions import (
    AgentExecutionError,
    AgentInactiveError,
    AgentNotFoundError,
)
from src.agents.metadata import AgentStatus
from src.api.dependencies.auth import get_current_user
from src.database.models import User
from src.schemas.agents import (
    AgentExecutionRequest,
    AgentInformationResponse,
    AgentListResponse,
)
from src.services.agent_service import AgentService


router = APIRouter(
    prefix="/agents",
    tags=["Agent Management"],
)

agent_service = AgentService()


@router.get(
    "",
    response_model=AgentListResponse,
)
def list_agents(
    agent_status: AgentStatus | None = Query(
        default=None,
        alias="status",
    ),
    current_user: User = Depends(get_current_user),
):
    """List available agents."""

    agents = agent_service.list_agents(status=agent_status)

    return AgentListResponse(
        total=len(agents),
        agents=agents,
    )


@router.get(
    "/{agent_id}",
    response_model=AgentInformationResponse,
)
def get_agent(
    agent_id: str,
    current_user: User = Depends(get_current_user),
):
    """Get information about an agent."""

    try:
        return agent_service.get_agent(agent_id)

    except AgentNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


@router.post(
    "/{agent_id}/execute",
)
async def execute_agent(
    agent_id: str,
    request: AgentExecutionRequest,
    current_user: User = Depends(get_current_user),
):
    """Execute an individual agent."""

    try:
        return await agent_service.execute_agent(
            agent_id=agent_id,
            task=request.task,
            tenant_id=current_user.tenant_id,
            user_id=current_user.id,
            conversation_id=request.conversation_id,
        )

    except AgentNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

    except AgentInactiveError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    except AgentExecutionError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Agent execution failed.",
        ) from exc

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc