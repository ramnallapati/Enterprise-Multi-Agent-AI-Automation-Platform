from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from src.approvals.exceptions import (
    ApprovalExpiredError,
    ApprovalPermissionError,
    ApprovalStateError,
)
from src.approvals.manager import ApprovalManager
from src.approvals.models import (
    ApprovalDecision,
    ApprovalDecisionRequest,
    ApprovalRequest,
    ApprovalStatus,
)


def make_request(
    approver=None,
    requested_at=None,
    expires_at=None,
):
    return ApprovalRequest(
        workflow_id=uuid4(),
        tenant_id=uuid4(),
        requested_by=uuid4(),
        agent_id="coding_agent",
        action_type="external_api_call",
        action_description="Call external service.",
        authorized_approver_ids=[approver or uuid4()],
        requested_at=requested_at or datetime.now(timezone.utc),
        expires_at=expires_at
        or datetime.now(timezone.utc) + timedelta(hours=2),
    )


@pytest.mark.asyncio
async def test_create_approval():
    manager = ApprovalManager()
    request = make_request()

    created = await manager.create_request(request)

    assert created.status == ApprovalStatus.PENDING

    history = await manager.get_history(
        created.approval_id,
        created.tenant_id,
    )

    assert len(history) == 1
    assert history[0].action == "request_created"


@pytest.mark.asyncio
async def test_approve_request():
    manager = ApprovalManager()
    approver = uuid4()
    request = make_request(approver=approver)

    await manager.create_request(request)

    result = await manager.decide(
        request.approval_id,
        request.tenant_id,
        approver,
        ApprovalDecisionRequest(
            decision=ApprovalDecision.APPROVE,
            comment="Approved.",
        ),
    )

    assert result.status == ApprovalStatus.APPROVED
    assert result.decided_by == approver


@pytest.mark.asyncio
async def test_reject_request():
    manager = ApprovalManager()
    approver = uuid4()
    request = make_request(approver=approver)

    await manager.create_request(request)

    result = await manager.decide(
        request.approval_id,
        request.tenant_id,
        approver,
        ApprovalDecisionRequest(
            decision=ApprovalDecision.REJECT,
            comment="Insufficient information.",
        ),
    )

    assert result.status == ApprovalStatus.REJECTED
    assert result.rejection_reason == "Insufficient information."


@pytest.mark.asyncio
async def test_unauthorized_user_cannot_approve():
    manager = ApprovalManager()
    request = make_request()

    await manager.create_request(request)

    with pytest.raises(ApprovalPermissionError):
        await manager.decide(
            request.approval_id,
            request.tenant_id,
            uuid4(),
            ApprovalDecisionRequest(
                decision=ApprovalDecision.APPROVE
            ),
        )


@pytest.mark.asyncio
async def test_cannot_decide_twice():
    manager = ApprovalManager()
    approver = uuid4()
    request = make_request(approver=approver)

    await manager.create_request(request)

    await manager.decide(
        request.approval_id,
        request.tenant_id,
        approver,
        ApprovalDecisionRequest(
            decision=ApprovalDecision.APPROVE
        ),
    )

    with pytest.raises(ApprovalStateError):
        await manager.decide(
            request.approval_id,
            request.tenant_id,
            approver,
            ApprovalDecisionRequest(
                decision=ApprovalDecision.REJECT
            ),
        )


@pytest.mark.asyncio
async def test_expired_request_cannot_be_approved():
    manager = ApprovalManager()
    approver = uuid4()
    now = datetime.now(timezone.utc)

    request = make_request(
        approver=approver,
        requested_at=now - timedelta(hours=2),
        expires_at=now - timedelta(hours=1),
    )

    await manager.create_request(request)

    with pytest.raises(ApprovalExpiredError):
        await manager.decide(
            request.approval_id,
            request.tenant_id,
            approver,
            ApprovalDecisionRequest(
                decision=ApprovalDecision.APPROVE
            ),
        )

    stored = await manager.repository.get(
        request.approval_id,
        request.tenant_id,
    )

    assert stored.status == ApprovalStatus.EXPIRED


@pytest.mark.asyncio
async def test_list_requests_by_approver():
    manager = ApprovalManager()
    approver = uuid4()
    request = make_request(approver=approver)

    await manager.create_request(request)

    results = await manager.list_requests(
        tenant_id=request.tenant_id,
        approver_id=approver,
    )

    assert len(results) == 1
    assert results[0].approval_id == request.approval_id