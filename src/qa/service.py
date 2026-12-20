from uuid import UUID

from src.qa.evaluator import QAEvaluator
from src.qa.exceptions import QAInputValidationError
from src.qa.models import (
    QAEvaluationRequest,
    QAEvaluationResult,
)


class QAService:
    """Application service for evaluating agent outputs."""

    def __init__(
        self,
        evaluator: QAEvaluator | None = None,
    ) -> None:
        self.evaluator = evaluator or QAEvaluator()

    async def evaluate_output(
        self,
        workflow_id: UUID,
        tenant_id: UUID,
        agent_id: str,
        task: str,
        output: str,
        minimum_score: float = 75.0,
        metadata: dict[str, str] | None = None,
    ) -> QAEvaluationResult:
        if not agent_id.strip():
            raise QAInputValidationError(
                "Agent ID cannot be empty."
            )

        try:
            request = QAEvaluationRequest(
                workflow_id=workflow_id,
                tenant_id=tenant_id,
                agent_id=agent_id,
                task=task,
                output=output,
                minimum_score=minimum_score,
                metadata=metadata or {},
            )
        except Exception as exc:
            raise QAInputValidationError(
                "Invalid QA evaluation input."
            ) from exc

        try:
            return self.evaluator.evaluate(request)
        except QAInputValidationError:
            raise
        except Exception as exc:
            raise QAInputValidationError(
                "QA evaluation could not be completed."
            ) from exc