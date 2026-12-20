
"""Tests for LangGraph checkpoint application service."""

from contextlib import asynccontextmanager
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from src.services.langgraph_checkpoint_service import (
    LangGraphCheckpointService,
)


class FakeCheckpointManager:
    """Fake checkpoint manager for isolated unit tests."""

    def __init__(self, checkpointer=None):
        self.checkpointer = checkpointer or MagicMock()

    @asynccontextmanager
    async def connection(self):
        yield self.checkpointer


@pytest.mark.asyncio
async def test_execute_delegates_to_orchestration_service():
    orchestration_service = MagicMock()

    orchestration_service.execute = AsyncMock(
        return_value={
            "workflow_id": "workflow-001",
            "status": "completed",
            "steps": [],
            "completed_step_ids": [],
            "shared_outputs": {},
        }
    )

    checkpoint_manager = FakeCheckpointManager()

    service = LangGraphCheckpointService(
        orchestration_service=orchestration_service,
        checkpoint_manager=checkpoint_manager,
    )

    result = await service.execute(
        task="Research AI automation tools",
        tenant_id="tenant-001",
        user_id="user-001",
        thread_id="thread-001",
        max_parallel_steps=3,
    )

    assert result["workflow_id"] == "workflow-001"
    assert result["status"] == "completed"

    orchestration_service.execute.assert_awaited_once_with(
        task="Research AI automation tools",
        tenant_id="tenant-001",
        user_id="user-001",
        max_parallel_steps=3,
        checkpointer=checkpoint_manager.checkpointer,
        thread_id="thread-001",
    )


@pytest.mark.asyncio
async def test_execute_rejects_empty_thread_id():
    service = LangGraphCheckpointService(
        orchestration_service=MagicMock(),
        checkpoint_manager=FakeCheckpointManager(),
    )

    with pytest.raises(ValueError, match="thread_id cannot be empty"):
        await service.execute(
            task="Research AI automation tools",
            tenant_id="tenant-001",
            user_id="user-001",
            thread_id=" ",
        )


@pytest.mark.asyncio
async def test_get_state_returns_none_when_checkpoint_missing():
    checkpointer = MagicMock()
    checkpointer.aget_tuple = AsyncMock(return_value=None)

    service = LangGraphCheckpointService(
        orchestration_service=MagicMock(),
        checkpoint_manager=FakeCheckpointManager(checkpointer),
    )

    result = await service.get_state(
        thread_id="thread-001",
    )

    assert result is None


@pytest.mark.asyncio
async def test_get_state_returns_saved_checkpoint():
    checkpointer = MagicMock()

    checkpointer.aget_tuple = AsyncMock(
        return_value=SimpleNamespace(
            config={
                "configurable": {
                    "checkpoint_id": "checkpoint-001",
                }
            },
            checkpoint={
                "channel_values": {
                    "status": "completed",
                }
            },
            metadata={
                "source": "loop",
            },
        )
    )

    service = LangGraphCheckpointService(
        orchestration_service=MagicMock(),
        checkpoint_manager=FakeCheckpointManager(checkpointer),
    )

    result = await service.get_state(
        thread_id="thread-001",
    )

    assert result["thread_id"] == "thread-001"
    assert result["checkpoint_id"] == "checkpoint-001"
    assert result["checkpoint"]["channel_values"]["status"] == "completed"
    assert result["metadata"]["source"] == "loop"


@pytest.mark.asyncio
async def test_get_state_rejects_empty_thread_id():
    service = LangGraphCheckpointService(
        orchestration_service=MagicMock(),
        checkpoint_manager=FakeCheckpointManager(),
    )

    with pytest.raises(ValueError, match="thread_id cannot be empty"):
        await service.get_state(thread_id="")
