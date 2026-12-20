"""Tool assignment and access-control definitions for agents."""

from dataclasses import dataclass

from src.agents.exceptions import ToolPermissionError


@dataclass(frozen=True)
class ToolDefinition:
    """Metadata describing an available tool."""

    tool_id: str
    name: str
    description: str
    category: str


class ToolAssignment:
    """Manage the tool permissions of individual agents."""

    def __init__(self):
        self._assignments: dict[str, set[str]] = {}

    def assign(
        self,
        agent_id: str,
        tool_id: str,
    ) -> None:
        """Assign a tool to an agent."""

        if not agent_id or not tool_id:
            raise ValueError("Agent ID and tool ID are required.")

        self._assignments.setdefault(agent_id, set()).add(tool_id)

    def revoke(
        self,
        agent_id: str,
        tool_id: str,
    ) -> None:
        """Revoke a tool from an agent."""

        assigned = self._assignments.get(agent_id)

        if assigned is not None:
            assigned.discard(tool_id)

    def is_allowed(
        self,
        agent_id: str,
        tool_id: str,
    ) -> bool:
        """Check whether an agent has access to a tool."""

        return tool_id in self._assignments.get(agent_id, set())

    def require_access(
        self,
        agent_id: str,
        tool_id: str,
    ) -> None:
        """Raise an exception if tool access is not assigned."""

        if not self.is_allowed(agent_id, tool_id):
            raise ToolPermissionError(
                f"Agent '{agent_id}' is not allowed to use "
                f"tool '{tool_id}'."
            )

    def get_assigned_tools(self, agent_id: str) -> list[str]:
        """Return an agent's assigned tool IDs."""

        return sorted(self._assignments.get(agent_id, set()))

    def remove_agent(self, agent_id: str) -> None:
        """Remove all tool assignments for an agent."""

        self._assignments.pop(agent_id, None)