"""Agent identity and capability metadata."""

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class AgentType(StrEnum):
    RESEARCH = "research"
    PLANNING = "planning"
    DATA_ANALYSIS = "data_analysis"
    CODING = "coding"


class AgentStatus(StrEnum):
    REGISTERED = "registered"
    ACTIVE = "active"
    INACTIVE = "inactive"


class AgentMetadata(BaseModel):
    """Describes an agent and its supported capabilities."""

    agent_id: str = Field(
        min_length=3,
        max_length=100,
        pattern=r"^[a-z0-9_-]+$",
    )

    name: str = Field(min_length=2, max_length=100)

    description: str = Field(min_length=5, max_length=500)

    agent_type: AgentType

    capabilities: list[str] = Field(default_factory=list)

    supported_tools: list[str] = Field(default_factory=list)

    version: str = "1.0.0"

    status: AgentStatus = AgentStatus.REGISTERED

    model_config = ConfigDict(extra="forbid")