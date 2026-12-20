from datetime import datetime, timezone
from uuid import UUID

from src.approvals.exceptions import (
    ApprovalExpiredError,
    ApprovalStateError,
)
from src.approvals.models import (
    ApprovalDecision,
    ApprovalDecisionRequest,
    ApprovalHistoryEntry,
    ApprovalRequest,
    ApprovalStatus,
)
from src.approvals.policies import ApprovalPolicy
from src.approvals.repository import InMemoryApprovalRepository


class ApprovalManager:
    """Manages the lifecycle of human approval requests."""

    def __init__(
        self,
        repository: InMemoryApprovalRepository | None = None,
        policy: ApprovalPolicy | None = None,
    ) -> None:
        self.repository = (
            repository or InMemoryApprovalRepository()
        )
        self.policy = policy or ApprovalPolicy()

    async def create_request(
        self,
        request: ApprovalRequest,
    ) -> ApprovalRequest:
        self.policy.validate_creation(request)

        created = await self.repository.create(request)

        history = ApprovalHistoryEntry(
            approval_id=created.approval_id,
            tenant_id=created.tenant_id,
            actor_id=created.requested_by,
            action="request_created",
            previous_status=None,
            new_status=ApprovalStatus.PENDING,
            comment="Approval request created.",
        )

        # Creation history is stored using the repository's
        # atomic transition method in a separate initial event.
        # The initial request itself remains pending.
        await self.repository.transition(
            approval_id=created.approval_id,
            tenant_id=created.tenant_id,
            expected_status=ApprovalStatus.PENDING,
            updates={},
            history_entry=history,
        )

        return created

    async def get_request(
        self,
        approval_id: UUID,
        tenant_id: UUID,
    ) -> ApprovalRequest:
        request = await self.repository.get(
            approval_id,
            tenant_id,
        )

        if (
            request.status == ApprovalStatus.PENDING
            and request.expires_at <= datetime.now(timezone.utc)
        ):
            return await self._expire(request)

        return request

    async def decide(
        self,
        approval_id: UUID,
        tenant_id: UUID,
        approver_id: UUID,
        decision_request: ApprovalDecisionRequest,
    ) -> ApprovalRequest:
        request = await self.repository.get(
            approval_id,
            tenant_id,
        )

        self.policy.validate_approver(request, approver_id)
        self.policy.ensure_pending(request)

        try:
            self.policy.ensure_not_expired(request)
        except ApprovalExpiredError:
            await self._expire(request)
            raise

        now = datetime.now(timezone.utc)

        if decision_request.decision == ApprovalDecision.APPROVE:
            new_status = ApprovalStatus.APPROVED
            action = "approved"
        else:
            new_status = ApprovalStatus.REJECTED
            action = "rejected"

        history = ApprovalHistoryEntry(
            approval_id=approval_id,
            tenant_id=tenant_id,
            actor_id=approver_id,
            action=action,
            previous_status=ApprovalStatus.PENDING,
            new_status=new_status,
            comment=decision_request.comment,
        )

        return await self.repository.transition(
            approval_id=approval_id,
            tenant_id=tenant_id,
            expected_status=ApprovalStatus.PENDING,
            updates={
                "status": new_status,
                "decided_at": now,
                "decided_by": approver_id,
                "rejection_reason": (
                    decision_request.comment
                    if new_status == ApprovalStatus.REJECTED
                    else None
                ),
            },
            history_entry=history,
        )

    async def list_requests(
        self,
        tenant_id: UUID,
        workflow_id: UUID | None = None,
        status: ApprovalStatus | None = None,
        approver_id: UUID | None = None,
        limit: int = 100,
    ) -> list[ApprovalRequest]:
        return await self.repository.list_requests(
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
    ) -> list[ApprovalHistoryEntry]:
        return await self.repository.get_history(
            approval_id,
            tenant_id,
        )

    async def expire_pending_requests(
        self,
        tenant_id: UUID,
        limit: int = 100,
    ) -> int:
        requests = await self.repository.list_requests(
            tenant_id=tenant_id,
            status=ApprovalStatus.PENDING,
            limit=limit,
        )

        expired_count = 0
        now = datetime.now(timezone.utc)

        for request in requests:
            if request.expires_at <= now:
                try:
                    await self._expire(request)
                    expired_count += 1
                except ApprovalStateError:
                    # Another request handler may have changed it.
                    continue

        return expired_count

    async def _expire(
        self,
        request: ApprovalRequest,
    ) -> ApprovalRequest:
        history = ApprovalHistoryEntry(
            approval_id=request.approval_id,
            tenant_id=request.tenant_id,
            actor_id=None,
            action="expired",
            previous_status=ApprovalStatus.PENDING,
            new_status=ApprovalStatus.EXPIRED,
            comment="Approval request expired.",
        )

        return await self.repository.transition(
            approval_id=request.approval_id,
            tenant_id=request.tenant_id,
            expected_status=ApprovalStatus.PENDING,
            updates={
                "status": ApprovalStatus.EXPIRED,
            },
            history_entry=history,
        )