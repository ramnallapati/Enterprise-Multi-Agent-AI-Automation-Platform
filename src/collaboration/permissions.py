from src.collaboration.exceptions import CollaborationPermissionError


class CollaborationAccessController:
    """Controls allowed agent-to-agent delegation."""

    DEFAULT_RULES: dict[str, set[str]] = {
        "research_agent": {
            "planning_agent",
            "data_analysis_agent",
        },
        "planning_agent": {
            "research_agent",
            "data_analysis_agent",
            "coding_agent",
        },
        "data_analysis_agent": {
            "research_agent",
            "coding_agent",
        },
        "coding_agent": {
            "research_agent",
            "data_analysis_agent",
        },
    }

    def __init__(
        self,
        rules: dict[str, set[str]] | None = None,
    ) -> None:
        source = rules if rules is not None else self.DEFAULT_RULES
        self._rules = {
            agent_id: set(targets)
            for agent_id, targets in source.items()
        }

    def is_allowed(
        self,
        source_agent_id: str,
        target_agent_id: str,
    ) -> bool:
        if source_agent_id == target_agent_id:
            return False

        return target_agent_id in self._rules.get(
            source_agent_id,
            set(),
        )

    def require_access(
        self,
        source_agent_id: str,
        target_agent_id: str,
    ) -> None:
        if not self.is_allowed(source_agent_id, target_agent_id):
            raise CollaborationPermissionError(
                f"{source_agent_id} is not authorized to delegate "
                f"to {target_agent_id}."
            )

    def assign(
        self,
        source_agent_id: str,
        target_agent_id: str,
    ) -> None:
        if source_agent_id == target_agent_id:
            raise CollaborationPermissionError(
                "An agent cannot delegate to itself."
            )

        self._rules.setdefault(source_agent_id, set()).add(
            target_agent_id
        )

    def revoke(
        self,
        source_agent_id: str,
        target_agent_id: str,
    ) -> bool:
        targets = self._rules.get(source_agent_id)

        if not targets or target_agent_id not in targets:
            return False

        targets.remove(target_agent_id)
        return True

    def get_allowed_targets(self, source_agent_id: str) -> set[str]:
        return set(self._rules.get(source_agent_id, set()))