"""Tests for agent tool assignments."""

import pytest

from src.agents.exceptions import ToolPermissionError
from src.tools.assignment import ToolAssignment


@pytest.fixture
def assignment():
    return ToolAssignment()


def test_assign_tool(assignment):
    assignment.assign(
        "research_agent",
        "web_search",
    )

    assert assignment.is_allowed(
        "research_agent",
        "web_search",
    )


def test_unassigned_tool_is_denied(assignment):
    assert not assignment.is_allowed(
        "research_agent",
        "code_executor",
    )


def test_require_assigned_tool(assignment):
    assignment.assign(
        "research_agent",
        "web_search",
    )

    assignment.require_access(
        "research_agent",
        "web_search",
    )


def test_require_unassigned_tool_fails(assignment):
    with pytest.raises(ToolPermissionError):
        assignment.require_access(
            "research_agent",
            "code_executor",
        )


def test_revoke_tool(assignment):
    assignment.assign(
        "research_agent",
        "web_search",
    )

    assignment.revoke(
        "research_agent",
        "web_search",
    )

    assert not assignment.is_allowed(
        "research_agent",
        "web_search",
    )


def test_get_assigned_tools(assignment):
    assignment.assign("research_agent", "web_search")
    assignment.assign("research_agent", "web_reader")

    tools = assignment.get_assigned_tools("research_agent")

    assert tools == ["web_reader", "web_search"]


def test_remove_agent_assignments(assignment):
    assignment.assign("research_agent", "web_search")

    assignment.remove_agent("research_agent")

    assert assignment.get_assigned_tools("research_agent") == []


def test_empty_assignment_is_rejected(assignment):
    with pytest.raises(ValueError):
        assignment.assign("", "web_search")