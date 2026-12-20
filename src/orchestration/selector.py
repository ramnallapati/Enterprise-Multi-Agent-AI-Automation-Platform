
from src.agents.metadata import AgentType
from src.orchestration.exceptions import AgentSelectionError


class AgentSelector:
    """Selects an available agent for a workflow task."""

    KEYWORD_MAPPING = {
        AgentType.RESEARCH: (
            "research",
            "search",
            "investigate",
            "find information",
            "compare",
            "analyze competitors",
        ),
        AgentType.PLANNING: (
            "plan",
            "planning",
            "strategy",
            "roadmap",
            "schedule",
            "organize",
        ),
        AgentType.DATA_ANALYSIS: (
            "data",
            "dataset",
            "csv",
            "statistics",
            "analytics",
            "visualization",
            "forecast",
        ),
        AgentType.CODING: (
            "code",
            "coding",
            "program",
            "python",
            "debug",
            "implement",
            "develop",
        ),
    }

    def select(
        self,
        task: str,
        registry,
        agent_id: str | None = None,
    ):
        agents = registry.list_agents()

        active_agents = [
            agent for agent in agents if agent.is_active
        ]

        if agent_id:
            selected = next(
                (
                    agent
                    for agent in active_agents
                    if agent.agent_id == agent_id
                ),
                None,
            )

            if selected is None:
                raise AgentSelectionError(
                    f"Active agent '{agent_id}' was not found."
                )

            return selected

        normalized_task = task.lower()

        selected_type = None

        for agent_type, keywords in self.KEYWORD_MAPPING.items():
            if any(
                keyword in normalized_task
                for keyword in keywords
            ):
                selected_type = agent_type
                break

        if selected_type is None:
            selected_type = AgentType.RESEARCH

        for agent in active_agents:
            if agent.metadata.agent_type == selected_type:
                return agent

        raise AgentSelectionError(
            f"No active agent available for "
            f"agent type '{selected_type}'."
        )
