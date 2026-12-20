
from src.tools.exceptions import ToolPermissionDeniedError


class ToolAccessController:
    """Controls which agents can execute which tools."""

    def __init__(self):
        self._permissions: dict[str, set[str]] = {}

    def assign(
        self,
        agent_id: str,
        tool_id: str,
    ) -> None:
        if not agent_id.strip() or not tool_id.strip():
            raise ValueError(
                "Agent ID and tool ID are required."
            )

        self._permissions.setdefault(
            agent_id,
            set(),
        ).add(tool_id)

    def revoke(
        self,
        agent_id: str,
        tool_id: str,
    ) -> None:
        self._permissions.get(
            agent_id,
            set(),
        ).discard(tool_id)

    def is_allowed(
        self,
        agent_id: str,
        tool_id: str,
    ) -> bool:
        return tool_id in self._permissions.get(
            agent_id,
            set(),
        )

    def require_access(
        self,
        agent_id: str,
        tool_id: str,
    ) -> None:
        if not self.is_allowed(agent_id, tool_id):
            raise ToolPermissionDeniedError(
                f"Agent '{agent_id}' cannot access "
                f"tool '{tool_id}'."
            )

    def get_assigned_tools(
        self,
        agent_id: str,
    ) -> set[str]:
        return set(
            self._permissions.get(agent_id, set())
        )

    def remove_agent(self, agent_id: str) -> None:
        self._permissions.pop(agent_id, None)
