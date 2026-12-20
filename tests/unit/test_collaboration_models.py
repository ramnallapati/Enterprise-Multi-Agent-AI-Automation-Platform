from uuid import uuid4

import pytest
from pydantic import ValidationError

from src.collaboration.models import (
    CollaborationMessage,
    MessageType,
)


def test_create_collaboration_message():
    message = CollaborationMessage(
        workflow_id=uuid4(),
        tenant_id=uuid4(),
        sender_agent_id="research_agent",
        receiver_agent_id="planning_agent",
        message_type=MessageType.REQUEST,
        subject="Research request",
        content="Research the requested topic.",
    )

    assert message.sender_agent_id == "research_agent"
    assert message.message_type == MessageType.REQUEST


def test_message_rejects_empty_content():
    with pytest.raises(ValidationError):
        CollaborationMessage(
            workflow_id=uuid4(),
            tenant_id=uuid4(),
            sender_agent_id="research_agent",
            receiver_agent_id="planning_agent",
            message_type=MessageType.REQUEST,
            subject="Research request",
            content="",
        )


def test_message_rejects_unknown_fields():
    with pytest.raises(ValidationError):
        CollaborationMessage(
            workflow_id=uuid4(),
            tenant_id=uuid4(),
            sender_agent_id="research_agent",
            receiver_agent_id="planning_agent",
            message_type=MessageType.REQUEST,
            subject="Research request",
            content="Research this.",
            unexpected="not allowed",
        )