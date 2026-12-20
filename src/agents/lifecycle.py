"""Agent lifecycle management."""

from src.agents.exceptions import AgentNotFoundError
from src.agents.metadata import AgentStatus
from src.agents.registry import AgentRegistry


class AgentLifecycleManager:
    """Control agent registration and operational lifecycle."""

    def __init__(self, registry: AgentRegistry):
        self.registry = registry

    def start(self, agent_id: str) -> None:
        """Activate an agent."""

        if not self.registry.exists(agent_id):
            raise AgentNotFoundError(
                f"Cannot start unknown agent '{agent_id}'."
            )

        self.registry.activate(agent_id)

    def stop(self, agent_id: str) -> None:
        """Deactivate an agent."""

        if not self.registry.exists(agent_id):
            raise AgentNotFoundError(
                f"Cannot stop unknown agent '{agent_id}'."
            )

        self.registry.deactivate(agent_id)

    def restart(self, agent_id: str) -> None:
        """Deactivate and reactivate an agent."""

        self.stop(agent_id)
        self.start(agent_id)

    def get_status(self, agent_id: str) -> AgentStatus:
        """Get an agent's lifecycle status."""

        agent = self.registry.get(agent_id)
        return agent.metadata.status