import asyncio
from uuid import uuid4

import pytest

from src.approvals.exceptions import ApprovalExecutionError
from src.approvals.execution_gate import ApprovalExecutionGate
from src.approvals.manager import ApprovalManager
from src.approvals.models import (
    ApprovalDecision,
    ApprovalDecisionRequest,
    ApprovalRequest,
    ApprovalStatus,
)


def make_request(approver):
    return ApprovalRequest(
        workflow_id=uuid4(),
        tenant_id=uuid4(),
        requested_by=uuid4(),
        agent_id="coding_agent",
        action_type="external_api_call",
        action_description="Execute external API action.",
        action_payload={"operation": "create_record"},
        authorized_approver_ids=[approver],
    )


@pytest.mark.asyncio
async def test_approved_action_executes():
    manager = ApprovalManager()
    approver = uuid4()
    request = make_request(approver)

    await manager.create_request(request)

    await manager.decide(
        request.approval_id,
        request.tenant_id,
        approver,
        ApprovalDecisionRequest(
            decision=ApprovalDecision.APPROVE
        ),
    )

    gate = ApprovalExecutionGate(manager.repository)

    async def fake_executor(approval):
        return {
            "executed": True,
            "action": approval.action_type,
        }

    result = await gate.execute(
        request.approval_id,
        request.tenant_id,
        fake_executor,
    )

    assert result.success is True
    assert result.status == ApprovalStatus.EXECUTED
    assert result.output["executed"] is True


@pytest.mark.asyncio
async def test_pending_action_cannot_execute():
    manager = ApprovalManager()
    approver = uuid4()
    request = make_request(approver)

    await manager.create_request(request)

    gate = ApprovalExecutionGate(manager.repository)

    async def fake_executor(approval):
        return {"executed": True}

    with pytest.raises(ApprovalExecutionError):
        await gate.execute(
            request.approval_id,
            request.tenant_id,
            fake_executor,
        )


@pytest.mark.asyncio
async def test_rejected_action_cannot_execute():
    manager = ApprovalManager()
    approver = uuid4()
    request = make_request(approver)

    await manager.create_request(request)

    await manager.decide(
        request.approval_id,
        request.tenant_id,
        approver,
        ApprovalDecisionRequest(
            decision=ApprovalDecision.REJECT
        ),
    )

    gate = ApprovalExecutionGate(manager.repository)

    async def fake_executor(approval):
        return {"executed": True}

    with pytest.raises(ApprovalExecutionError):
        await gate.execute(
            request.approval_id,
            request.tenant_id,
            fake_executor,
        )


@pytest.mark.asyncio
async def test_failed_action_is_recorded():
    manager = ApprovalManager()
    approver = uuid4()
    request = make_request(approver)

    await manager.create_request(request)

    await manager.decide(
        request.approval_id,
        request.tenant_id,
        approver,
        ApprovalDecisionRequest(
            decision=ApprovalDecision.APPROVE
        ),
    )

    gate = ApprovalExecutionGate(manager.repository)

    async def failing_executor(approval):
        raise RuntimeError("External service unavailable")

    result = await gate.execute(
        request.approval_id,
        request.tenant_id,
        failing_executor,
    )

    assert result.success is False
    assert result.status == ApprovalStatus.EXECUTION_FAILED

    stored = await manager.repository.get(
        request.approval_id,
        request.tenant_id,
    )

    assert stored.status == ApprovalStatus.EXECUTION_FAILED
    assert stored.execution_error == "External service unavailable"


@pytest.mark.asyncio
async def test_action_cannot_execute_twice():
    manager = ApprovalManager()
    approver = uuid4()
    request = make_request(approver)

    await manager.create_request(request)

    await manager.decide(
        request.approval_id,
        request.tenant_id,
        approver,
        ApprovalDecisionRequest(
            decision=ApprovalDecision.APPROVE
        ),
    )

    gate = ApprovalExecutionGate(manager.repository)
    execution_count = 0

    async def fake_executor(approval):
        nonlocal execution_count
        execution_count += 1
        await asyncio.sleep(0.01)
        return {"executed": True}

    first, second = await asyncio.gather(
        gate.execute(
            request.approval_id,
            request.tenant_id,
            fake_executor,
        ),
        gate.execute(
            request.approval_id,
            request.tenant_id,
            fake_executor,
        ),
        return_exceptions=True,
    )

    assert execution_count == 1

    outcomes = [first, second]
    assert sum(
        isinstance(item, ApprovalExecutionError)
        for item in outcomes
    ) == 1