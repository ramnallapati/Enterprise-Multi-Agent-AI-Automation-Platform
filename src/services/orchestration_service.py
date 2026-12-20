
from src.orchestration.orchestrator import MultiAgentOrchestrator
from src.services.agent_service import AgentService


class OrchestrationService:
    """Application service for multi-agent workflows."""

    def __init__(self, agent_service=None):
        self.agent_service = (
            agent_service
            if agent_service is not None
            else AgentService()
        )

        self.orchestrator = MultiAgentOrchestrator(
            self.agent_service
        )

    async def execute(
        self,
        task: str,
        tenant_id: str,
        user_id: str,
        steps=None,
        max_parallel_steps: int = 3,
    ):
        return await self.orchestrator.execute_workflow(
            task=task,
            tenant_id=tenant_id,
            user_id=user_id,
            steps=steps,
            max_parallel_steps=max_parallel_steps,
        )
