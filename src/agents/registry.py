"""Central registry for specialized agents."""

from threading import RLock

from src.agents.base import BaseAgent
from src.agents.exceptions import (
    AgentAlreadyRegisteredError,
    AgentNotFoundError,
)
from src.agents.metadata import AgentStatus


class AgentRegistry:
    """Register, retrieve and manage agents."""

    def __init__(self):
        self._agents: dict[str, BaseAgent] = {}
        self._lock = RLock()

    def register(self, agent: BaseAgent) -> None:
        """Register a new agent."""

        with self._lock:
            if agent.agent_id in self._agents:
                raise AgentAlreadyRegisteredError(
                    f"Agent '{agent.agent_id}' is already registered."
                )

            agent.deactivate()
            agent.metadata.status = AgentStatus.REGISTERED

            self._agents[agent.agent_id] = agent

    def get(self, agent_id: str) -> BaseAgent:
        """Retrieve an agent by its ID."""

        with self._lock:
            agent = self._agents.get(agent_id)

            if agent is None:
                raise AgentNotFoundError(
                    f"Agent '{agent_id}' was not found."
                )

            return agent

    def activate(self, agent_id: str) -> BaseAgent:
        """Activate a registered agent."""

        with self._lock:
            agent = self.get(agent_id)
            agent.activate()
            return agent

    def deactivate(self, agent_id: str) -> BaseAgent:
        """Deactivate a registered agent."""

        with self._lock:
            agent = self.get(agent_id)
            agent.deactivate()
            return agent

    def unregister(self, agent_id: str) -> BaseAgent:
        """Remove an agent from the registry."""

        with self._lock:
            agent = self.get(agent_id)
            agent.deactivate()
            del self._agents[agent_id]
            return agent

    def list_agents(
        self,
        status: AgentStatus | None = None,
    ) -> list[BaseAgent]:
        """Return registered agents, optionally filtered by status."""

        with self._lock:
            agents = list(self._agents.values())

            if status is not None:
                agents = [
                    agent
                    for agent in agents
                    if agent.metadata.status == status
                ]

            return sorted(
                agents,
                key=lambda agent: agent.agent_id,
            )

    def exists(self, agent_id: str) -> bool:
        """Check whether an agent exists."""

        with self._lock:
            return agent_id in self._agents

    def count(self) -> int:
        """Return the number of registered agents."""

        with self._lock:
            return len(self._agents)