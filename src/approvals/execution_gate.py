import time
from collections.abc import Awaitable, Callable
from datetime import datetime, timezone
from uuid import UUID

from src.approvals.exceptions import (
    ApprovalExecutionError,
)
from src.approvals.models import (
    ApprovalExecutionResult,
    ApprovalHistoryEntry,
    ApprovalRequest,
    ApprovalStatus,
)
from src.approvals.repository import InMemoryApprovalRepository


ApprovalExecutor = Callable[
    [ApprovalRequest],
    Awaitable[dict[str, object]],
]


class ApprovalExecutionGate:
    """Executes actions only after an approved request is claimed."""

    def __init__(
        self,
        repository: InMemoryApprovalRepository,
    ) -> None:
        self.repository = repository

    async def execute(
        self,
        approval_id: UUID,
        tenant_id: UUID,
        executor: ApprovalExecutor,
    ) -> ApprovalExecutionResult:
        started = time.perf_counter()

        request = await self.repository.get(
            approval_id,
            tenant_id,
        )

        if request.status != ApprovalStatus.APPROVED:
            raise ApprovalExecutionError(
                "Only approved requests can be executed."
            )

        claimed_at = datetime.now(timezone.utc)

        claim_history = ApprovalHistoryEntry(
            approval_id=approval_id,
            tenant_id=tenant_id,
            actor_id=None,
            action="execution_started",
            previous_status=ApprovalStatus.APPROVED,
            new_status=ApprovalStatus.EXECUTING,
            comment="Approved action claimed for execution.",
        )

        # Atomic state transition: only one caller can claim it.
        claimed_request = await self.repository.transition(
            approval_id=approval_id,
            tenant_id=tenant_id,
            expected_status=ApprovalStatus.APPROVED,
            updates={
                "status": ApprovalStatus.EXECUTING,
                "execution_started_at": claimed_at,
            },
            history_entry=claim_history,
        )

        try:
            output = await executor(claimed_request)

            if not isinstance(output, dict):
                raise TypeError(
                    "Approval executor must return a dictionary."
                )

            completed_at = datetime.now(timezone.utc)

            success_history = ApprovalHistoryEntry(
                approval_id=approval_id,
                tenant_id=tenant_id,
                actor_id=None,
                action="execution_completed",
                previous_status=ApprovalStatus.EXECUTING,
                new_status=ApprovalStatus.EXECUTED,
                comment="Approved action executed successfully.",
            )

            await self.repository.transition(
                approval_id=approval_id,
                tenant_id=tenant_id,
                expected_status=ApprovalStatus.EXECUTING,
                updates={
                    "status": ApprovalStatus.EXECUTED,
                    "executed_at": completed_at,
                },
                history_entry=success_history,
            )

            elapsed = (time.perf_counter() - started) * 1000

            return ApprovalExecutionResult(
                approval_id=approval_id,
                success=True,
                status=ApprovalStatus.EXECUTED,
                output=output,
                execution_time_ms=elapsed,
            )

        except Exception as exc:
            failed_at = datetime.now(timezone.utc)

            failure_history = ApprovalHistoryEntry(
                approval_id=approval_id,
                tenant_id=tenant_id,
                actor_id=None,
                action="execution_failed",
                previous_status=ApprovalStatus.EXECUTING,
                new_status=ApprovalStatus.EXECUTION_FAILED,
                comment="Approved action execution failed.",
            )

            await self.repository.transition(
                approval_id=approval_id,
                tenant_id=tenant_id,
                expected_status=ApprovalStatus.EXECUTING,
                updates={
                    "status": ApprovalStatus.EXECUTION_FAILED,
                    "executed_at": failed_at,
                    "execution_error": str(exc)[:2000],
                },
                history_entry=failure_history,
            )

            elapsed = (time.perf_counter() - started) * 1000

            return ApprovalExecutionResult(
                approval_id=approval_id,
                success=False,
                status=ApprovalStatus.EXECUTION_FAILED,
                error="Approved action execution failed.",
                execution_time_ms=elapsed,
            )