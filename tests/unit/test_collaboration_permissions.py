import pytest

from src.collaboration.exceptions import (
    CollaborationPermissionError,
)
from src.collaboration.permissions import (
    CollaborationAccessController,
)


def test_default_delegation_permission():
    permissions = CollaborationAccessController()

    assert permissions.is_allowed(
        "research_agent",
        "planning_agent",
    )


def test_unapproved_delegation_is_denied():
    permissions = CollaborationAccessController()

    assert not permissions.is_allowed(
        "research_agent",
        "coding_agent",
    )

    with pytest.raises(CollaborationPermissionError):
        permissions.require_access(
            "research_agent",
            "coding_agent",
        )


def test_agent_cannot_delegate_to_itself():
    permissions = CollaborationAccessController()

    assert not permissions.is_allowed(
        "research_agent",
        "research_agent",
    )


def test_assign_and_revoke_permission():
    permissions = CollaborationAccessController()

    permissions.assign(
        "research_agent",
        "coding_agent",
    )

    assert permissions.is_allowed(
        "research_agent",
        "coding_agent",
    )

    assert permissions.revoke(
        "research_agent",
        "coding_agent",
    )

    assert not permissions.is_allowed(
        "research_agent",
        "coding_agent",
    )