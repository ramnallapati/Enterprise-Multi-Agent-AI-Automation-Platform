
import pytest

from src.tools.audit import ToolAuditLogger
from src.tools.builtin.calculator import SafeCalculatorTool
from src.tools.executor import ToolExecutor
from src.tools.permissions import ToolAccessController
from src.tools.registry import ToolRegistry
from src.tools.schemas import ToolStatus


@pytest.fixture
def executor():
    registry = ToolRegistry()
    registry.register(SafeCalculatorTool())

    permissions = ToolAccessController()
    permissions.assign("coding_agent", "calculator")

    audit = ToolAuditLogger()

    return ToolExecutor(
        registry=registry,
        permissions=permissions,
        audit_logger=audit,
    ), audit


@pytest.mark.asyncio
async def test_successful_tool_execution(executor):
    tool_executor, audit = executor

    result = await tool_executor.execute(
        tool_id="calculator",
        arguments={"expression": "10 + 20"},
        agent_id="coding_agent",
        tenant_id="tenant-1",
        user_id="user-1",
    )

    assert result.status == ToolStatus.SUCCESS
    assert result.result["result"] == 30
    assert audit.count() == 1


@pytest.mark.asyncio
async def test_denied_tool_execution(executor):
    tool_executor, audit = executor

    result = await tool_executor.execute(
        tool_id="calculator",
        arguments={"expression": "10 + 20"},
        agent_id="research_agent",
        tenant_id="tenant-1",
        user_id="user-1",
    )

    assert result.status == ToolStatus.DENIED
    assert result.result is None
    assert audit.count() == 1


@pytest.mark.asyncio
async def test_unknown_tool_execution(executor):
    tool_executor, audit = executor

    result = await tool_executor.execute(
        tool_id="missing_tool",
        arguments={},
        agent_id="coding_agent",
        tenant_id="tenant-1",
        user_id="user-1",
    )

    assert result.status == ToolStatus.FAILED
    assert audit.count() == 1


@pytest.mark.asyncio
async def test_invalid_tool_arguments(executor):
    tool_executor, audit = executor

    result = await tool_executor.execute(
        tool_id="calculator",
        arguments={"unexpected": "value"},
        agent_id="coding_agent",
        tenant_id="tenant-1",
        user_id="user-1",
    )

    assert result.status == ToolStatus.FAILED
    assert audit.count() == 1


def test_audit_filtering():
    from src.tools.schemas import ToolAuditRecord

    audit = ToolAuditLogger()

    audit.record(
        ToolAuditRecord(
            tool_id="calculator",
            agent_id="coding_agent",
            tenant_id="tenant-1",
            user_id="user-1",
            status=ToolStatus.SUCCESS,
            execution_time_ms=2,
        )
    )

    audit.record(
        ToolAuditRecord(
            tool_id="datetime",
            agent_id="research_agent",
            tenant_id="tenant-2",
            user_id="user-2",
            status=ToolStatus.SUCCESS,
            execution_time_ms=3,
        )
    )

    assert len(audit.list_records(tenant_id="tenant-1")) == 1
    assert len(audit.list_records(agent_id="research_agent")) == 1
    assert len(audit.list_records()) == 2
