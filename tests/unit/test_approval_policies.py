from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from src.approvals.exceptions import (
    ApprovalPermissionError,
    ApprovalStateError,
)
from src.approvals.models import ApprovalRequest
from src.approvals.policies import ApprovalPolicy


def make_request(requester=None, approvers=None):
    return ApprovalRequest(
        workflow_id=uuid4(),
        tenant_id=uuid4(),
        requested_by=requester or uuid4(),
        agent_id="research_agent",
        action_type="send_notification",
        action_description="Send notification.",
        authorized_approver_ids=approvers or [uuid4()],
    )


def test_valid_request_creation():
    policy = ApprovalPolicy()

    request = make_request()

    policy.validate_creation(request)


def test_self_approval_is_denied():
    requester = uuid4()
    policy = ApprovalPolicy()

    request = make_request(
        requester=requester,
        approvers=[requester],
    )

    with pytest.raises(ApprovalPermissionError):
        policy.validate_creation(request)


def test_unauthorized_approver_is_denied():
    policy = ApprovalPolicy()
    request = make_request()

    with pytest.raises(ApprovalPermissionError):
        policy.validate_approver(request, uuid4())


def test_approved_reviewer_is_allowed():
    policy = ApprovalPolicy()
    approver = uuid4()

    request = make_request(approvers=[approver])

    policy.validate_approver(request, approver)


def test_expiry_limit_is_enforced():
    policy = ApprovalPolicy(max_expiry_hours=24)

    now = datetime.now(timezone.utc)

    request = ApprovalRequest(
        workflow_id=uuid4(),
        tenant_id=uuid4(),
        requested_by=uuid4(),
        agent_id="research_agent",
        action_type="send_notification",
        action_description="Send notification.",
        authorized_approver_ids=[uuid4()],
        requested_at=now,
        expires_at=now + timedelta(hours=48),
    )

    with pytest.raises(ApprovalStateError):
        policy.validate_creation(request)