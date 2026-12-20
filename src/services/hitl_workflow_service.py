
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Awaitable, Callable
from uuid import UUID

from src.approvals.manager import ApprovalManager
from src.approvals.models import ApprovalDecision, ApprovalRequest
from src.approvals.policies import ApprovalPolicy
from src.approvals.repository import InMemoryApprovalRepository
from src.approvals.execution_gate import ApprovalExecutionGate

from src.qa.agent import QAAgent
from src.qa.models import QAEvaluationRequest


@dataclass
class ApprovalDecisionCommand:
    """
    Small adapter for the Phase 10 ApprovalManager.decide interface.

    Phase 10's manager accepts a decision_request object with
    decision and rejection_reason attributes.
    """

    decision: ApprovalDecision
    rejection_reason: str | None = None


WorkflowExecutor = Callable[
    [ApprovalRequest],
    Awaitable[Any],
]


class HITLWorkflowService:
    def __init__(
        self,
        approval_manager: ApprovalManager,
        execution_gate: ApprovalExecutionGate,
        qa_agent: QAAgent,
    ) -> None:
        self.approval_manager = approval_manager
        self.execution_gate = execution_gate
        self.qa_agent = qa_agent
        self._executors: dict[str, WorkflowExecutor] = {}

    def register_executor(
        self,
        action_type: str,
        executor: WorkflowExecutor,
    ) -> None:
        if not action_type.strip():
            raise ValueError("action_type cannot be empty")

        if action_type in self._executors:
            raise ValueError(
                f"Executor already registered for: {action_type}"
            )

        self._executors[action_type] = executor

    def unregister_executor(self, action_type: str) -> None:
        self._executors.pop(action_type, None)

    async def submit_for_review(
        self,
        *,
        tenant_id: UUID,
        requested_by: UUID,
        submission: Any,
    ) -> tuple[Any, ApprovalRequest | None]:
        qa_request = QAEvaluationRequest(
            workflow_id=submission.workflow_id,
            tenant_id=tenant_id,
            agent_id=submission.agent_id,
            task=submission.task,
            output=submission.output,
        )

        qa_result = await self.qa_agent.evaluate(qa_request)

        if not qa_result.requires_human_review:
            return qa_result, None

        approval_request = ApprovalRequest(
            workflow_id=submission.workflow_id,
            tenant_id=tenant_id,
            requested_by=requested_by,
            agent_id=submission.agent_id,
            action_type=submission.action_type,
            action_description=submission.action_description,
            action_payload={
                **submission.action_payload,
                "qa_evaluation_id": str(qa_result.evaluation_id),
                "qa_decision": qa_result.decision.value,
                "qa_score": qa_result.overall_score,
            },
            priority=submission.priority,
            authorized_approver_ids=(
                submission.authorized_approver_ids
            ),
            expires_at=(
                datetime.now(timezone.utc)
                + timedelta(hours=submission.expires_in_hours)
            ),
        )

        created = await self.approval_manager.create_request(
            approval_request
        )

        return qa_result, created

    async def get_approval(
        self,
        approval_id: UUID,
        tenant_id: UUID,
    ) -> ApprovalRequest:
        return await self.approval_manager.get_request(
            approval_id,
            tenant_id,
        )

    async def decide(
        self,
        *,
        approval_id: UUID,
        tenant_id: UUID,
        approver_id: UUID,
        decision: ApprovalDecision,
        rejection_reason: str | None = None,
    ) -> ApprovalRequest:
        if (
            decision == ApprovalDecision.REJECT
            and not rejection_reason
        ):
            raise ValueError(
                "A rejection reason is required"
            )

        command = ApprovalDecisionCommand(
            decision=decision,
            rejection_reason=rejection_reason,
        )

        return await self.approval_manager.decide(
            approval_id,
            tenant_id,
            approver_id,
            command,
        )

    async def modify_request(
        self,
        *,
        approval_id: UUID,
        tenant_id: UUID,
        requested_by: UUID,
        action_description: str,
        action_payload: dict[str, Any],
        reason: str,
    ) -> ApprovalRequest:
        """
        Modification creates a replacement approval request.

        The original request is marked rejected as superseded.
        The replacement must receive its own human approval.
        """

        original = await self.get_approval(
            approval_id,
            tenant_id,
        )

        if original.status.value != "pending":
            raise ValueError(
                "Only pending approval requests can be modified"
            )

        replacement = ApprovalRequest(
            workflow_id=original.workflow_id,
            tenant_id=original.tenant_id,
            requested_by=requested_by,
            agent_id=original.agent_id,
            action_type=original.action_type,
            action_description=action_description,
            action_payload={
                **action_payload,
                "modification_reason": reason,
                "supersedes_approval_id": str(
                    original.approval_id
                ),
            },
            priority=original.priority,
            authorized_approver_ids=(
                original.authorized_approver_ids
            ),
            expires_at=original.expires_at,
        )

        new_request = await self.approval_manager.create_request(
            replacement
        )

        try:
            await self.decide(
                approval_id=approval_id,
                tenant_id=tenant_id,
                approver_id=requested_by,
                decision=ApprovalDecision.REJECT,
                rejection_reason=(
                    f"Superseded by modified request "
                    f"{new_request.approval_id}"
                ),
            )
        except Exception:
            # Best-effort cleanup: do not leave the replacement
            # pending if the original could not be superseded.
            try:
                await self.decide(
                    approval_id=new_request.approval_id,
                    tenant_id=tenant_id,
                    approver_id=requested_by,
                    decision=ApprovalDecision.REJECT,
                    rejection_reason=(
                        "Replacement failed because the original "
                        "request could not be superseded."
                    ),
                )
            except Exception:
                pass
            raise

        return new_request

    async def list_approvals(
        self,
        *,
        tenant_id: UUID,
        workflow_id: UUID | None = None,
        status: Any = None,
        approver_id: UUID | None = None,
        limit: int = 100,
    ) -> list[ApprovalRequest]:
        return await self.approval_manager.list_requests(
            tenant_id=tenant_id,
            workflow_id=workflow_id,
            status=status,
            approver_id=approver_id,
            limit=limit,
        )

    async def get_history(
        self,
        approval_id: UUID,
        tenant_id: UUID,
    ) -> list[Any]:
        return await self.approval_manager.get_history(
            approval_id,
            tenant_id,
        )

    async def resume_approved_work(
        self,
        approval_id: UUID,
        tenant_id: UUID,
    ) -> Any:
        approval = await self.get_approval(
            approval_id,
            tenant_id,
        )

        executor = self._executors.get(approval.action_type)

        if executor is None:
            raise ValueError(
                "No workflow executor is registered for "
                f"action type '{approval.action_type}'"
            )

        async def execute_approved_request(
            approved_request: ApprovalRequest,
        ) -> Any:
            return await executor(approved_request)

        return await self.execution_gate.execute(
            approval_id,
            tenant_id,
            execute_approved_request,
        )


def create_hitl_service():
    repository = InMemoryApprovalRepository()

    approval_manager = ApprovalManager(
        repository=repository,
    )

    execution_gate = ApprovalExecutionGate(
        repository=repository,
    )

    qa_agent = QAAgent()

    return HITLWorkflowService(
        approval_manager=approval_manager,
        execution_gate=execution_gate,
        qa_agent=qa_agent,
    )

hitl_workflow_service = create_hitl_service()
