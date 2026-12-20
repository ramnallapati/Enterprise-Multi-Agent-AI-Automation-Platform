
from src.agents.base import BaseAgent
from src.agents.metadata import AgentMetadata, AgentType
from src.llm.service import get_llm_service


class PlanningAgent(BaseAgent):
    """LLM-powered planning and task decomposition agent."""

    def __init__(self):
        metadata = AgentMetadata(
            agent_id="planning_agent",
            name="Planning Agent",
            description=(
                "Creates structured plans, milestones, "
                "dependencies, and execution strategies."
            ),
            agent_type=AgentType.PLANNING,
            capabilities=[
                "task_planning",
                "project_roadmaps",
                "milestone_definition",
                "risk_identification",
            ],
            supported_tools=[],
            version="2.0.0",
        )

        super().__init__(metadata=metadata)

    
    async def process(self, task, context):
        result = await get_llm_service().generate_for_agent(
            agent_type=AgentType.PLANNING,
            task=task,
            context_metadata=context.metadata,
            agent_id=self.agent_id,
            tenant_id=str(context.tenant_id),
            user_id=str(context.user_id),
        )

        return {
            "agent": self.agent_id,
            "execution_mode": "llm_with_tools",
            "answer": result["content"],
            "provider": result["provider"],
            "model": result["model"],
            "usage": result["usage"],
            "tool_calls": result["tool_calls"],
        }
