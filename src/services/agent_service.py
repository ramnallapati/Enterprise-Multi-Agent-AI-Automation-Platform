"""Application service for managing and executing agents."""

from uuid import UUID

from src.agents.context import AgentContext
from src.agents.exceptions import AgentNotFoundError
from src.agents.lifecycle import AgentLifecycleManager
from src.agents.metadata import AgentStatus
from src.agents.registry import AgentRegistry
from src.agents.result import AgentResult
from src.agents.specialized import (
    CodingAgent,
    DataAnalysisAgent,
    PlanningAgent,
    ResearchAgent,
)
from src.tools.assignment import ToolAssignment
from src.agents.exceptions import AgentNotFoundError

class AgentService:
    """Coordinate the agent registry and lifecycle."""

    def __init__(self):
        self.registry = AgentRegistry()
        self.lifecycle = AgentLifecycleManager(self.registry)
        self.tool_assignment = ToolAssignment()

        self._register_default_agents()

    def _register_default_agents(self) -> None:
        """Register and activate built-in specialized agents."""

        agents = [
            ResearchAgent(),
            PlanningAgent(),
            DataAnalysisAgent(),
            CodingAgent(),
        ]

        for agent in agents:
            self.registry.register(agent)

            for tool_id in agent.metadata.supported_tools:
                self.tool_assignment.assign(
                    agent_id=agent.agent_id,
                    tool_id=tool_id,
                )

            self.lifecycle.start(agent.agent_id)

    def list_agents(
        self,
        status: AgentStatus | None = None,
    ) -> list[dict]:
        """Return public agent information."""

        agents = self.registry.list_agents(status=status)

        return [
            {
                "agent_id": agent.metadata.agent_id,
                "name": agent.metadata.name,
                "description": agent.metadata.description,
                "agent_type": agent.metadata.agent_type.value,
                "capabilities": agent.metadata.capabilities,
                "supported_tools": self.tool_assignment.get_assigned_tools(
                    agent.agent_id
                ),
                "version": agent.metadata.version,
                "status": agent.metadata.status.value,
            }
            for agent in agents
        ]

    def get_agent(self, agent_id: str) -> dict:
        """Retrieve public information about one agent."""

        agent = self.registry.get(agent_id)

        return {
            "agent_id": agent.metadata.agent_id,
            "name": agent.metadata.name,
            "description": agent.metadata.description,
            "agent_type": agent.metadata.agent_type.value,
            "capabilities": agent.metadata.capabilities,
            "supported_tools": self.tool_assignment.get_assigned_tools(
                agent.agent_id
            ),
            "version": agent.metadata.version,
            "status": agent.metadata.status.value,
        }

    async def execute_agent(
        self,
        agent_id: str,
        task: str,
        tenant_id: UUID,
        user_id: UUID,
        conversation_id: UUID | None = None,
    ) -> AgentResult:
        """Execute an agent using an authenticated user's context."""

        agent = self.registry.get(agent_id)

        context = AgentContext(
            tenant_id=tenant_id,
            user_id=user_id,
            conversation_id=conversation_id,
        )

        return await agent.execute(
            task=task,
            context=context,
        )

    def activate_agent(self, agent_id: str) -> None:
        """Activate a registered agent."""

        self.lifecycle.start(agent_id)

    def deactivate_agent(self, agent_id: str) -> None:
        """Deactivate a registered agent."""

        self.lifecycle.stop(agent_id)

    def get_agent_status(self, agent_id: str) -> AgentStatus:
        """Return the current agent lifecycle status."""

        return self.lifecycle.get_status(agent_id)