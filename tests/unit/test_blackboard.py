from uuid import uuid4

import pytest

from src.collaboration.blackboard import SharedBlackboard
from src.collaboration.exceptions import BlackboardError


@pytest.mark.asyncio
async def test_write_and_read_entry():
    board = SharedBlackboard()
    workflow_id = uuid4()
    tenant_id = uuid4()

    await board.write(
        workflow_id=workflow_id,
        tenant_id=tenant_id,
        key="research_findings",
        value={"summary": "AI automation research"},
        created_by="research_agent",
    )

    entry = await board.read(
        workflow_id,
        "research_findings",
        tenant_id,
    )

    assert entry is not None
    assert entry.value["summary"] == "AI automation research"


@pytest.mark.asyncio
async def test_read_missing_entry():
    board = SharedBlackboard()

    entry = await board.read(
        uuid4(),
        "missing",
        uuid4(),
    )

    assert entry is None


@pytest.mark.asyncio
async def test_tenant_cannot_read_another_tenants_entry():
    board = SharedBlackboard()
    workflow_id = uuid4()

    await board.write(
        workflow_id=workflow_id,
        tenant_id=uuid4(),
        key="private_data",
        value={"secret": "tenant data"},
        created_by="research_agent",
    )

    with pytest.raises(BlackboardError):
        await board.read(
            workflow_id,
            "private_data",
            uuid4(),
        )


@pytest.mark.asyncio
async def test_update_existing_entry():
    board = SharedBlackboard()
    workflow_id = uuid4()
    tenant_id = uuid4()

    first = await board.write(
        workflow_id,
        tenant_id,
        "analysis",
        {"version": 1},
        "data_analysis_agent",
    )

    updated = await board.write(
        workflow_id,
        tenant_id,
        "analysis",
        {"version": 2},
        "data_analysis_agent",
    )

    assert updated.entry_id == first.entry_id
    assert updated.value["version"] == 2


@pytest.mark.asyncio
async def test_delete_entry():
    board = SharedBlackboard()
    workflow_id = uuid4()
    tenant_id = uuid4()

    await board.write(
        workflow_id,
        tenant_id,
        "temporary",
        {"value": "test"},
        "research_agent",
    )

    deleted = await board.delete(
        workflow_id,
        "temporary",
        tenant_id,
    )

    assert deleted is True
    assert await board.read(
        workflow_id,
        "temporary",
        tenant_id,
    ) is None