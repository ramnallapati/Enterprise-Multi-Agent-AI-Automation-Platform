from uuid import uuid4

import pytest

from src.collaboration.exceptions import (
    InvalidCollaborationMessageError,
)
from src.collaboration.message_bus import AgentMessageBus
from src.collaboration.models import (
    CollaborationMessage,
    MessageType,
)


def make_message(workflow_id, sender, receiver):
    return CollaborationMessage(
        workflow_id=workflow_id,
        tenant_id=uuid4(),
        sender_agent_id=sender,
        receiver_agent_id=receiver,
        message_type=MessageType.REQUEST,
        subject="Test",
        content="Test message",
    )


@pytest.mark.asyncio
async def test_publish_and_read_inbox():
    bus = AgentMessageBus()
    workflow_id = uuid4()

    message = make_message(
        workflow_id,
        "research_agent",
        "planning_agent",
    )

    await bus.publish(message)

    inbox = await bus.get_inbox(
        workflow_id,
        "planning_agent",
    )

    assert len(inbox) == 1
    assert inbox[0].message_id == message.message_id


@pytest.mark.asyncio
async def test_message_bus_filters_workflows():
    bus = AgentMessageBus()

    await bus.publish(
        make_message(uuid4(), "research_agent", "planning_agent")
    )

    inbox = await bus.get_inbox(
        uuid4(),
        "planning_agent",
    )

    assert inbox == []


@pytest.mark.asyncio
async def test_agent_cannot_message_itself():
    bus = AgentMessageBus()

    with pytest.raises(InvalidCollaborationMessageError):
        await bus.publish(
            make_message(
                uuid4(),
                "research_agent",
                "research_agent",
            )
        )


@pytest.mark.asyncio
async def test_clear_workflow():
    bus = AgentMessageBus()
    workflow_id = uuid4()

    await bus.publish(
        make_message(
            workflow_id,
            "research_agent",
            "planning_agent",
        )
    )

    removed = await bus.clear_workflow(workflow_id)

    assert removed == 1
    assert await bus.count() == 0