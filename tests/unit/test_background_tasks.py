"""Tests for registered Celery background tasks."""

from src.workers.tasks import (
    execute_agent_workflow,
    ingest_knowledge,
)


def test_workflow_task_is_registered():
    assert execute_agent_workflow.name == "platform.execute_agent_workflow"


def test_knowledge_task_is_registered():
    assert ingest_knowledge.name == "platform.ingest_knowledge"


def test_workflow_task_retry_configuration():
    assert execute_agent_workflow.max_retries == 3


def test_knowledge_task_retry_configuration():
    assert ingest_knowledge.max_retries == 3


def test_workflow_task_is_bound():
    assert execute_agent_workflow.__class__.__bound__ is True


def test_knowledge_task_is_bound():
    assert ingest_knowledge.__class__.__bound__ is True