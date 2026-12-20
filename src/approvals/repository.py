import asyncio
from uuid import UUID

from src.approvals.exceptions import (
    ApprovalNotFoundError,
    ApprovalStateError,
)
from src.approvals.models import (
    ApprovalHistoryEntry,
    ApprovalRequest,
    ApprovalStatus,
)


class InMemoryApprovalRepository:
    """Thread-safe in-memory repository for approval records."""

    def __init__(self, max_records: int = 10000) -> None:
        if max_records < 1:
            raise ValueError("max_records must be greater than zero.")

        self._requests: dict[UUID, ApprovalRequest] = {}
        self._history: list[ApprovalHistoryEntry] = []
        self._max_records = max_records
        self._lock = asyncio.Lock()

    async def create(
        self,
        request: ApprovalRequest,
    ) -> ApprovalRequest:
        async with self._lock:
            if request.approval_id in self._requests:
                raise ApprovalStateError(
                    "Approval request already exists."
                )

            if len(self._requests) >= self._max_records:
                raise ApprovalStateError(
                    "Approval repository capacity reached."
                )

            stored = request.model_copy(deep=True)
            self._requests[request.approval_id] = stored

            return stored.model_copy(deep=True)

    async def get(
        self,
        approval_id: UUID,
        tenant_id: UUID,
    ) -> ApprovalRequest:
        async with self._lock:
            request = self._requests.get(approval_id)

            if request is None or request.tenant_id != tenant_id:
                raise ApprovalNotFoundError(
                    "Approval request was not found."
                )

            return request.model_copy(deep=True)

    async def transition(
        self,
        approval_id: UUID,
        tenant_id: UUID,
        expected_status: ApprovalStatus,
        updates: dict[str, object],
        history_entry: ApprovalHistoryEntry,
    ) -> ApprovalRequest:
        async with self._lock:
            request = self._requests.get(approval_id)

            if request is None or request.tenant_id != tenant_id:
                raise ApprovalNotFoundError(
                    "Approval request was not found."
                )

            if request.status != expected_status:
                raise ApprovalStateError(
                    "Approval request status changed. "
                    "Refresh the request and try again."
                )

            updated_data = request.model_dump()
            updated_data.update(updates)

            updated_request = ApprovalRequest.model_validate(
                updated_data
            )

            self._requests[approval_id] = updated_request
            self._history.append(history_entry)

            return updated_request.model_copy(deep=True)

    async def list_requests(
        self,
        tenant_id: UUID,
        workflow_id: UUID | None = None,
        status: ApprovalStatus | None = None,
        approver_id: UUID | None = None,
        limit: int = 100,
    ) -> list[ApprovalRequest]:
        if limit < 1:
            raise ValueError("limit must be greater than zero.")

        async with self._lock:
            requests = [
                request.model_copy(deep=True)
                for request in self._requests.values()
                if request.tenant_id == tenant_id
                and (
                    workflow_id is None
                    or request.workflow_id == workflow_id
                )
                and (
                    status is None
                    or request.status == status
                )
                and (
                    approver_id is None
                    or approver_id in request.authorized_approver_ids
                )
            ]

        requests.sort(
            key=lambda item: item.requested_at,
            reverse=True,
        )

        return requests[:limit]

    async def get_history(
        self,
        approval_id: UUID,
        tenant_id: UUID,
    ) -> list[ApprovalHistoryEntry]:
        async with self._lock:
            request = self._requests.get(approval_id)

            if request is None or request.tenant_id != tenant_id:
                raise ApprovalNotFoundError(
                    "Approval request was not found."
                )

            return [
                entry.model_copy(deep=True)
                for entry in self._history
                if entry.approval_id == approval_id
                and entry.tenant_id == tenant_id
            ]

    async def count(self) -> int:
        async with self._lock:
            return len(self._requests)