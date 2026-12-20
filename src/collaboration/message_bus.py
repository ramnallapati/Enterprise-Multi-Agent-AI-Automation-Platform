import asyncio
from collections import deque
from uuid import UUID

from src.collaboration.exceptions import (
    AgentCommunicationError,
    InvalidCollaborationMessageError,
)
from src.collaboration.models import CollaborationMessage


class AgentMessageBus:
    """In-memory message bus for agent-to-agent communication."""

    def __init__(self, max_messages: int = 10000) -> None:
        if max_messages < 1:
            raise ValueError("max_messages must be greater than zero.")

        self._messages: deque[CollaborationMessage] = deque(
            maxlen=max_messages
        )
        self._lock = asyncio.Lock()

    async def publish(
        self,
        message: CollaborationMessage,
    ) -> CollaborationMessage:
        if message.sender_agent_id == message.receiver_agent_id:
            raise InvalidCollaborationMessageError(
                "An agent cannot send a message to itself."
            )

        async with self._lock:
            try:
                self._messages.append(message)
            except Exception as exc:
                raise AgentCommunicationError(
                    "Unable to publish collaboration message."
                ) from exc

        return message

    async def get_messages(
        self,
        workflow_id: UUID,
        agent_id: str | None = None,
        limit: int = 100,
    ) -> list[CollaborationMessage]:
        if limit < 1:
            raise ValueError("limit must be greater than zero.")

        async with self._lock:
            messages = [
                message
                for message in self._messages
                if message.workflow_id == workflow_id
                and (
                    agent_id is None
                    or message.receiver_agent_id == agent_id
                    or message.sender_agent_id == agent_id
                )
            ]

        return messages[-limit:]

    async def get_inbox(
        self,
        workflow_id: UUID,
        agent_id: str,
        limit: int = 100,
    ) -> list[CollaborationMessage]:
        if limit < 1:
            raise ValueError("limit must be greater than zero.")

        async with self._lock:
            messages = [
                message
                for message in self._messages
                if message.workflow_id == workflow_id
                and message.receiver_agent_id == agent_id
            ]

        return messages[-limit:]

    async def clear_workflow(self, workflow_id: UUID) -> int:
        async with self._lock:
            original_count = len(self._messages)

            retained = [
                message
                for message in self._messages
                if message.workflow_id != workflow_id
            ]

            self._messages = deque(
                retained,
                maxlen=self._messages.maxlen,
            )

            return original_count - len(self._messages)

    async def count(self) -> int:
        async with self._lock:
            return len(self._messages)