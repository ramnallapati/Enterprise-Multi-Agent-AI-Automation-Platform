
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest

from src.approvals.models import ApprovalDecision, ApprovalRequest
from src.qa.models import QADecision

from src.services.hitl_workflow_service import HITLWorkflowService


class FakeQAAgent:
    async def evaluate(self, request):
        return SimpleNamespace(
            evaluation_id=uuid4(),
            decision=QADecision.REVISION_REQUIRED,
            overall_score=62.0,
            requires_human_review=True,
        )


class FakeApprovalManager:
    def __init__(self):
        self.created_requests = []
        self.decisions = []
        self.requests = {}

    async def create_request(self, request):
        self.created_requests.append(request)
        self.requests[request.approval_id] = request
        return request

    async def get_request(self, approval_id, tenant_id):
        request = self.requests.get(approval_id)

        if request is None or request.tenant_id != tenant_id:
            raise ValueError("Approval not found")

        return request

    async def decide(
        self,
        approval_id,
        tenant_id,
        approver_id,
        decision_request,
    ):
        self.decisions.append(
            (
                approval_id,
                tenant_id,
                approver_id,
                decision_request,
            )
        )

        request = self.requests[approval_id]

        if decision_request.decision == ApprovalDecision.APPROVE:
            request.status = "approved"
        else:
            request.status = "rejected"

        return request

    async def list_requests(
        self,
        tenant_id,
        workflow_id=None,
        status=None,
        approver_id=None,
        limit=100,
    ):
        return [
            item
            for item in self.requests.values()
            if item.tenant_id == tenant_id
        ]

    async def get_history(self, approval_id, tenant_id):
        return []


class FakeExecutionGate:
    async def execute(self, approval_id, tenant_id, executor):
        request = self.manager.requests[approval_id]
        return await executor(request)

    def __init__(self, manager):
        self.manager = manager


@pytest.fixture
def service():
    manager = FakeApprovalManager()

    return HITLWorkflowService(
        approval_manager=manager,
        execution_gate=FakeExecutionGate(manager),
        qa_agent=FakeQAAgent(),
    )


@pytest.mark.asyncio
async def test_qa_creates_human_approval_request(service):
    tenant_id = uuid4()
    user_id = uuid4()

    submission = SimpleNamespace(
        workflow_id=uuid4(),
        agent_id="research_agent",
        task="Research the requested business topic",
        output="A short research result requiring further review.",
        action_type="research_result",
        action_description="Review research output",
        action_payload={"content": "Research output"},
        authorized_approver_ids=[uuid4()],
        priority="medium",
        expires_in_hours=24,
    )

    qa_result, approval = await service.submit_for_review(
        tenant_id=tenant_id,
        requested_by=user_id,
        submission=submission,
    )

    assert qa_result.requires_human_review is True
    assert approval is not None
    assert approval.tenant_id == tenant_id
    assert approval.requested_by == user_id
    assert approval.action_type == "research_result"
    assert len(service.approval_manager.created_requests) == 1


@pytest.mark.asyncio
async def test_approved_work_uses_registered_executor(service):
    tenant_id = uuid4()
    user_id = uuid4()
    workflow_id = uuid4()

    approval = ApprovalRequest(
        workflow_id=workflow_id,
        tenant_id=tenant_id,
        requested_by=user_id,
        agent_id="planning_agent",
        action_type="planning_result",
        action_description="Execute approved plan",
        action_payload={"plan": "Example plan"},
        priority="medium",
        authorized_approver_ids=[uuid4()],
        expires_at=(
            datetime.now(timezone.utc) + timedelta(hours=24)
        ),
    )

    service.approval_manager.requests[approval.approval_id] = (
        approval
    )

    executed = []

    async def fake_executor(approved_request):
        executed.append(approved_request.approval_id)
        return {"execution_status": "completed"}

    service.register_executor(
        "planning_result",
        fake_executor,
    )

    result = await service.resume_approved_work(
        approval.approval_id,
        tenant_id,
    )

    assert result["execution_status"] == "completed"
    assert executed == [approval.approval_id]


@pytest.mark.asyncio
async def test_resume_fails_without_registered_executor(service):
    tenant_id = uuid4()
    user_id = uuid4()

    approval = ApprovalRequest(
        workflow_id=uuid4(),
        tenant_id=tenant_id,
        requested_by=user_id,
        agent_id="research_agent",
        action_type="unregistered_action",
        action_description="Unregistered action",
        action_payload={},
        priority="medium",
        authorized_approver_ids=[uuid4()],
        expires_at=(
            datetime.now(timezone.utc) + timedelta(hours=24)
        ),
    )

    service.approval_manager.requests[approval.approval_id] = (
        approval
    )

    with pytest.raises(ValueError, match="No workflow executor"):
        await service.resume_approved_work(
            approval.approval_id,
            tenant_id,
        )


@pytest.mark.asyncio
async def test_rejection_requires_reason(service):
    with pytest.raises(
        ValueError,
        match="rejection reason is required",
    ):
        await service.decide(
            approval_id=uuid4(),
            tenant_id=uuid4(),
            approver_id=uuid4(),
            decision=ApprovalDecision.REJECT,
            rejection_reason=None,
        )
