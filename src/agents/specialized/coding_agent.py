
from src.agents.base import BaseAgent
from src.agents.metadata import AgentMetadata, AgentType
from src.llm.service import get_llm_service


class CodingAgent(BaseAgent):
    """LLM-powered software development and debugging agent."""

    def __init__(self):
        metadata = AgentMetadata(
            agent_id="coding_agent",
            name="Coding Agent",
            description=(
                "Generates code, explains implementations, "
                "and recommends debugging strategies."
            ),
            agent_type=AgentType.CODING,
            capabilities=[
                "code_generation",
                "code_explanation",
                "debugging_guidance",
                "unit_test_generation",
            ],
            supported_tools=[],
            version="2.0.0",
        )

        super().__init__(metadata=metadata)

    
    async def process(self, task, context):
        result = await get_llm_service().generate_for_agent(
            agent_type=AgentType.CODING,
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

