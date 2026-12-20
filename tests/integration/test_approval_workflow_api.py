
"""Integration tests for HITL approval API route registration."""

from src.main import app


def test_hitl_approval_routes_registered():
    paths = set(app.openapi()["paths"])

    expected_paths = {
        "/api/v1/approvals/review",
        "/api/v1/approvals/",
        "/api/v1/approvals/{approval_id}",
        "/api/v1/approvals/{approval_id}/decision",
        "/api/v1/approvals/{approval_id}/modify",
        "/api/v1/approvals/{approval_id}/history",
        "/api/v1/approvals/{approval_id}/resume",
    }

    missing_paths = expected_paths - paths

    assert not missing_paths, (
        f"Missing HITL approval routes: {missing_paths}"
    )
