from uuid import uuid4

import pytest

from src.approvals.exceptions import (
    ApprovalNotFoundError,
    ApprovalStateError,
)
from src.approvals.models import (
    ApprovalHistoryEntry,
    ApprovalRequest,
    ApprovalStatus,
)
from src.approvals.repository import InMemoryApprovalRepository


def make_request():
    return ApprovalRequest(
        workflow_id=uuid4(),
        tenant_id=uuid4(),
        requested_by=uuid4(),
        agent_id="research_agent",
        action_type="send_notification",
        action_description="Send notification.",
        authorized_approver_ids=[uuid4()],
    )


@pytest.mark.asyncio
async def test_create_and_get_request():
    repository = InMemoryApprovalRepository()
    request = make_request()

    await repository.create(request)

    stored = await repository.get(
        request.approval_id,
        request.tenant_id,
    )

    assert stored.approval_id == request.approval_id


@pytest.mark.asyncio
async def test_tenant_cannot_access_another_tenants_request():
    repository = InMemoryApprovalRepository()
    request = make_request()

    await repository.create(request)

    with pytest.raises(ApprovalNotFoundError):
        await repository.get(
            request.approval_id,
            uuid4(),
        )


@pytest.mark.asyncio
async def test_atomic_status_transition():
    repository = InMemoryApprovalRepository()
    request = make_request()

    await repository.create(request)

    history = ApprovalHistoryEntry(
        approval_id=request.approval_id,
        tenant_id=request.tenant_id,
        action="approved",
        previous_status=ApprovalStatus.PENDING,
        new_status=ApprovalStatus.APPROVED,
    )

    updated = await repository.transition(
        approval_id=request.approval_id,
        tenant_id=request.tenant_id,
        expected_status=ApprovalStatus.PENDING,
        updates={"status": ApprovalStatus.APPROVED},
        history_entry=history,
    )

    assert updated.status == ApprovalStatus.APPROVED


@pytest.mark.asyncio
async def test_invalid_expected_status_is_rejected():
    repository = InMemoryApprovalRepository()
    request = make_request()

    await repository.create(request)

    history = ApprovalHistoryEntry(
        approval_id=request.approval_id,
        tenant_id=request.tenant_id,
        action="approved",
        previous_status=ApprovalStatus.APPROVED,
        new_status=ApprovalStatus.APPROVED,
    )

    with pytest.raises(ApprovalStateError):
        await repository.transition(
            approval_id=request.approval_id,
            tenant_id=request.tenant_id,
            expected_status=ApprovalStatus.APPROVED,
            updates={},
            history_entry=history,
        )


@pytest.mark.asyncio
async def test_history_is_recorded():
    repository = InMemoryApprovalRepository()
    request = make_request()

    await repository.create(request)

    history = ApprovalHistoryEntry(
        approval_id=request.approval_id,
        tenant_id=request.tenant_id,
        action="request_created",
        new_status=ApprovalStatus.PENDING,
    )

    await repository.transition(
        request.approval_id,
        request.tenant_id,
        ApprovalStatus.PENDING,
        {},
        history,
    )

    entries = await repository.get_history(
        request.approval_id,
        request.tenant_id,
    )

    assert len(entries) == 1
    assert entries[0].action == "request_created"