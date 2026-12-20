
from functools import lru_cache

from src.tools.audit import ToolAuditLogger
from src.tools.builtin import register_builtin_tools
from src.tools.executor import ToolExecutor
from src.tools.permissions import ToolAccessController
from src.tools.registry import ToolRegistry


@lru_cache(maxsize=1)
def get_tool_runtime():
    """Create the application-wide tool runtime."""

    registry = ToolRegistry()
    permissions = ToolAccessController()
    audit_logger = ToolAuditLogger()

    register_builtin_tools(registry)

    agent_permissions = {
        "research_agent": [
            "datetime",
            "text_analysis",
        ],
        "planning_agent": [
            "datetime",
            "calculator",
        ],
        "data_analysis_agent": [
            "datetime",
            "calculator",
            "text_analysis",
        ],
        "coding_agent": [
            "datetime",
            "calculator",
            "text_analysis",
        ],
    }

    for agent_id, tool_ids in agent_permissions.items():
        for tool_id in tool_ids:
            permissions.assign(agent_id, tool_id)

    executor = ToolExecutor(
        registry=registry,
        permissions=permissions,
        audit_logger=audit_logger,
    )

    return {
        "registry": registry,
        "permissions": permissions,
        "audit_logger": audit_logger,
        "executor": executor,
    }
