
"""Tests for Celery application configuration."""

from src.workers.celery_app import celery_app


def test_celery_application_is_configured():
    assert celery_app.main == "enterprise_multi_agent_platform"


def test_json_serialization_is_enabled():
    assert celery_app.conf.task_serializer == "json"
    assert celery_app.conf.result_serializer == "json"
    assert "json" in celery_app.conf.accept_content


def test_worker_reliability_configuration():
    assert celery_app.conf.task_acks_late is True
    assert celery_app.conf.task_reject_on_worker_lost is True
    assert celery_app.conf.worker_prefetch_multiplier == 1


def test_background_queues_are_configured():
    queue_names = {
        queue.name
        for queue in celery_app.conf.task_queues
    }

    assert "agent_workflows" in queue_names
    assert "knowledge_ingestion" in queue_names


def test_task_routes_are_configured():
    routes = celery_app.conf.task_routes

    assert (
        routes["platform.execute_agent_workflow"]["queue"]
        == "agent_workflows"
    )

    assert (
        routes["platform.ingest_knowledge"]["queue"]
        == "knowledge_ingestion"
    )


def test_task_time_limits():
    assert celery_app.conf.task_time_limit == 1800
    assert celery_app.conf.task_soft_time_limit == 1500
