from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from pydantic import ValidationError

from src.approvals.models import (
    ApprovalDecision,
    ApprovalDecisionRequest,
    ApprovalPriority,
    ApprovalRequest,
    ApprovalStatus,
)


def make_request():
    return ApprovalRequest(
        workflow_id=uuid4(),
        tenant_id=uuid4(),
        requested_by=uuid4(),
        agent_id="coding_agent",
        action_type="external_api_call",
        action_description="Send an external API request.",
        authorized_approver_ids=[uuid4()],
    )


def test_create_approval_request():
    request = make_request()

    assert request.status == ApprovalStatus.PENDING
    assert request.priority == ApprovalPriority.MEDIUM
    assert request.approval_id is not None


def test_request_has_expiry():
    request = make_request()

    assert request.expires_at > request.requested_at


def test_reject_duplicate_approvers():
    approver_id = uuid4()

    with pytest.raises(ValidationError):
        ApprovalRequest(
            workflow_id=uuid4(),
            tenant_id=uuid4(),
            requested_by=uuid4(),
            agent_id="research_agent",
            action_type="test",
            action_description="Test approval.",
            authorized_approver_ids=[
                approver_id,
                approver_id,
            ],
        )


def test_expiry_must_be_after_request_time():
    now = datetime.now(timezone.utc)

    with pytest.raises(ValidationError):
        ApprovalRequest(
            workflow_id=uuid4(),
            tenant_id=uuid4(),
            requested_by=uuid4(),
            agent_id="research_agent",
            action_type="test",
            action_description="Test approval.",
            authorized_approver_ids=[uuid4()],
            requested_at=now,
            expires_at=now - timedelta(minutes=1),
        )


def test_approval_decision_request():
    decision = ApprovalDecisionRequest(
        decision=ApprovalDecision.APPROVE,
        comment="Reviewed and approved.",
    )

    assert decision.decision == ApprovalDecision.APPROVE