from uuid import UUID

from src.qa.models import QAEvaluationResult
from src.qa.service import QAService


class QAAgent:
    """
    Quality assurance agent adapter.

    This component is intentionally independent of BaseAgent's
    AgentType enum. It can be called by the orchestration layer
    without modifying the existing agent metadata or registry.
    """

    def __init__(
        self,
        service: QAService | None = None,
    ) -> None:
        self.service = service or QAService()

    async def evaluate(
        self,
        workflow_id: UUID,
        tenant_id: UUID,
        agent_id: str,
        task: str,
        output: str,
        minimum_score: float = 75.0,
    ) -> QAEvaluationResult:
        return await self.service.evaluate_output(
            workflow_id=workflow_id,
            tenant_id=tenant_id,
            agent_id=agent_id,
            task=task,
            output=output,
            minimum_score=minimum_score,
        )