import asyncio
from collections import deque
from uuid import UUID

from src.collaboration.models import (
    CollaborationEvent,
    CollaborationEventType,
)


class CollaborationEventTracker:
    """Tracks collaboration activity for workflow observability."""

    def __init__(self, max_events: int = 10000) -> None:
        if max_events < 1:
            raise ValueError("max_events must be greater than zero.")

        self._events: deque[CollaborationEvent] = deque(
            maxlen=max_events
        )
        self._lock = asyncio.Lock()

    async def record(
        self,
        workflow_id: UUID,
        tenant_id: UUID,
        event_type: CollaborationEventType,
        agent_id: str,
        description: str,
        metadata: dict[str, str] | None = None,
    ) -> CollaborationEvent:
        event = CollaborationEvent(
            workflow_id=workflow_id,
            tenant_id=tenant_id,
            event_type=event_type,
            agent_id=agent_id,
            description=description,
            metadata=metadata or {},
        )

        async with self._lock:
            self._events.append(event)

        return event

    async def get_events(
        self,
        workflow_id: UUID,
        tenant_id: UUID,
        limit: int = 100,
    ) -> list[CollaborationEvent]:
        if limit < 1:
            raise ValueError("limit must be greater than zero.")

        async with self._lock:
            events = [
                event
                for event in self._events
                if event.workflow_id == workflow_id
                and event.tenant_id == tenant_id
            ]

        return events[-limit:]

    async def clear_workflow(
        self,
        workflow_id: UUID,
        tenant_id: UUID,
    ) -> int:
        async with self._lock:
            original_count = len(self._events)

            retained = [
                event
                for event in self._events
                if not (
                    event.workflow_id == workflow_id
                    and event.tenant_id == tenant_id
                )
            ]

            self._events = deque(
                retained,
                maxlen=self._events.maxlen,
            )

            return original_count - len(self._events)