
import pytest

from src.tools.exceptions import ToolPermissionDeniedError
from src.tools.permissions import ToolAccessController


def test_assign_permission():
    permissions = ToolAccessController()

    permissions.assign("research_agent", "datetime")

    assert permissions.is_allowed(
        "research_agent",
        "datetime",
    )


def test_revoke_permission():
    permissions = ToolAccessController()

    permissions.assign("research_agent", "datetime")
    permissions.revoke("research_agent", "datetime")

    assert not permissions.is_allowed(
        "research_agent",
        "datetime",
    )


def test_agent_cannot_access_unassigned_tool():
    permissions = ToolAccessController()

    with pytest.raises(ToolPermissionDeniedError):
        permissions.require_access(
            "research_agent",
            "calculator",
        )


def test_get_assigned_tools():
    permissions = ToolAccessController()

    permissions.assign("research_agent", "datetime")
    permissions.assign("research_agent", "text_analysis")

    assigned = permissions.get_assigned_tools(
        "research_agent"
    )

    assert assigned == {
        "datetime",
        "text_analysis",
    }


def test_remove_agent_permissions():
    permissions = ToolAccessController()

    permissions.assign("research_agent", "datetime")
    permissions.remove_agent("research_agent")

    assert permissions.get_assigned_tools(
        "research_agent"
    ) == set()


def test_empty_agent_id_is_rejected():
    permissions = ToolAccessController()

    with pytest.raises(ValueError):
        permissions.assign("", "calculator")
