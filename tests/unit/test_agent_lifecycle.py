"""Tests for agent lifecycle management."""

import pytest

from src.agents.exceptions import AgentNotFoundError
from src.agents.lifecycle import AgentLifecycleManager
from src.agents.metadata import AgentStatus
from src.agents.registry import AgentRegistry
from src.agents.specialized import ResearchAgent


@pytest.fixture
def lifecycle():
    registry = AgentRegistry()
    registry.register(ResearchAgent())

    return AgentLifecycleManager(registry)


def test_start_agent(lifecycle):
    lifecycle.start("research_agent")

    assert lifecycle.get_status(
        "research_agent"
    ) == AgentStatus.ACTIVE


def test_stop_agent(lifecycle):
    lifecycle.start("research_agent")
    lifecycle.stop("research_agent")

    assert lifecycle.get_status(
        "research_agent"
    ) == AgentStatus.INACTIVE


def test_restart_agent(lifecycle):
    lifecycle.start("research_agent")
    lifecycle.stop("research_agent")
    lifecycle.restart("research_agent")

    assert lifecycle.get_status(
        "research_agent"
    ) == AgentStatus.ACTIVE


def test_start_unknown_agent(lifecycle):
    with pytest.raises(AgentNotFoundError):
        lifecycle.start("unknown_agent")


def test_stop_unknown_agent(lifecycle):
    with pytest.raises(AgentNotFoundError):
        lifecycle.stop("unknown_agent")