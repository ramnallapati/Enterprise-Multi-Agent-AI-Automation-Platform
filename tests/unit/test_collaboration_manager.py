from uuid import uuid4

import pytest

from src.agents.result import AgentExecutionStatus
from src.collaboration.exceptions import (
    CollaborationPermissionError,
)
from src.collaboration.manager import CollaborationManager
from src.collaboration.models import (
    CollaborationEventType,
    DelegationRequest,
)


class FakeAgent:
    def __init__(self, agent_id, output=None, should_fail=False):
        self.agent_id = agent_id
        self.output = output or {"answer": "Completed"}
        self.should_fail = should_fail

    async def execute(self, task, context):
        assert task
        assert context.tenant_id
        assert context.user_id

        if self.should_fail:
            return type(
                "FakeResult",
                (),
                {
                    "status": AgentExecutionStatus.FAILED,
                    "output": None,
                    "error": "Execution failed",
                },
            )()

        return type(
            "FakeResult",
            (),
            {
                "status": AgentExecutionStatus.SUCCESS,
                "output": self.output,
                "error": None,
            },
        )()


class FakeRegistry:
    def __init__(self, agents):
        self.agents = {
            agent.agent_id: agent
            for agent in agents
        }

    def get(self, agent_id):
        if agent_id not in self.agents:
            raise KeyError(agent_id)

        return self.agents[agent_id]


@pytest.fixture
def manager():
    registry = FakeRegistry(
        [
            FakeAgent("research_agent"),
            FakeAgent(
                "planning_agent",
                output={"plan": "Step 1, Step 2"},
            ),
            FakeAgent(
                "data_analysis_agent",
                should_fail=True,
            ),
            FakeAgent("coding_agent"),
        ]
    )

    return CollaborationManager(registry=registry)


@pytest.mark.asyncio
async def test_successful_task_delegation(manager):
    workflow_id = uuid4()
    tenant_id = uuid4()
    user_id = uuid4()

    request = DelegationRequest(
        workflow_id=workflow_id,
        tenant_id=tenant_id,
        user_id=user_id,
        source_agent_id="research_agent",
        target_agent_id="planning_agent",
        task="Create a plan from the research.",
    )

    result = await manager.delegate_task(request)

    assert result.success is True
    assert result.output == {"plan": "Step 1, Step 2"}

    inbox = await manager.get_inbox(
        workflow_id,
        tenant_id,
        "research_agent",
    )

    assert len(inbox) == 1
    assert inbox[0].sender_agent_id == "planning_agent"


@pytest.mark.asyncio
async def test_delegation_permission_is_enforced(manager):
    request = DelegationRequest(
        workflow_id=uuid4(),
        tenant_id=uuid4(),
        user_id=uuid4(),
        source_agent_id="research_agent",
        target_agent_id="coding_agent",
        task="Write code.",
    )

    with pytest.raises(CollaborationPermissionError):
        await manager.delegate_task(request)


@pytest.mark.asyncio
async def test_failed_agent_execution_is_recorded(manager):
    workflow_id = uuid4()
    tenant_id = uuid4()

    request = DelegationRequest(
        workflow_id=workflow_id,
        tenant_id=tenant_id,
        user_id=uuid4(),
        source_agent_id="research_agent",
        target_agent_id="data_analysis_agent",
        task="Analyze the data.",
    )

    result = await manager.delegate_task(request)

    assert result.success is False
    assert result.error == "Execution failed"

    events = await manager.get_workflow_events(
        workflow_id,
        tenant_id,
    )

    assert any(
        event.event_type == CollaborationEventType.TASK_FAILED
        for event in events
    )


@pytest.mark.asyncio
async def test_send_agent_message(manager):
    workflow_id = uuid4()
    tenant_id = uuid4()

    message = await manager.send_message(
        workflow_id=workflow_id,
        tenant_id=tenant_id,
        sender_agent_id="research_agent",
        receiver_agent_id="planning_agent",
        subject="Research findings",
        content="The research is complete.",
    )

    assert message.sender_agent_id == "research_agent"
    assert message.receiver_agent_id == "planning_agent"

    inbox = await manager.get_inbox(
        workflow_id,
        tenant_id,
        "planning_agent",
    )

    assert len(inbox) == 1
    assert inbox[0].content == "The research is complete."