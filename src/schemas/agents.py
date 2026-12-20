"""Request and response schemas for agent APIs."""

from uuid import UUID

from pydantic import BaseModel, Field

from src.agents.metadata import AgentStatus, AgentType


class AgentExecutionRequest(BaseModel):
    """Request to execute an individual agent."""

    task: str = Field(
        min_length=1,
        max_length=10_000,
    )

    conversation_id: UUID | None = None


class AgentInformationResponse(BaseModel):
    """Public information about a registered agent."""

    agent_id: str
    name: str
    description: str
    agent_type: AgentType
    capabilities: list[str]
    supported_tools: list[str]
    version: str
    status: AgentStatus


class AgentListResponse(BaseModel):
    """List of registered agents."""

    total: int
    agents: list[AgentInformationResponse]


class AgentLifecycleResponse(BaseModel):
    """Agent lifecycle operation result."""

    agent_id: str
    status: AgentStatus
    message: str