from src.evaluation.evaluation_service import EvaluationService
from src.evaluation.models import EvaluationCategory


def test_evaluation_service_saves_agent_result():
    service = EvaluationService()

    result = service.evaluate_agent(
        agent_name="research_agent",
        expected_answer="Research completed",
        actual_answer="Research completed",
    )

    saved = service.get_result(result.evaluation_id)

    assert saved is not None
    assert saved.evaluation_id == result.evaluation_id


def test_evaluation_service_saves_workflow_result():
    service = EvaluationService()

    result = service.evaluate_workflow(
        workflow_name="research_workflow",
        expected_steps=["research"],
        completed_steps=["research"],
    )

    assert service.get_result(result.evaluation_id) is not None


def test_evaluation_service_lists_results_by_category():
    service = EvaluationService()

    service.evaluate_agent(
        agent_name="research_agent",
        expected_answer="done",
        actual_answer="done",
    )
    service.evaluate_workflow(
        workflow_name="research_workflow",
        expected_steps=["research"],
        completed_steps=["research"],
    )

    results = service.list_results(
        category=EvaluationCategory.AGENT
    )

    assert len(results) == 1
    assert results[0].category == EvaluationCategory.AGENT


def test_evaluation_service_summary():
    service = EvaluationService()

    service.evaluate_agent(
        agent_name="agent_one",
        expected_answer="done",
        actual_answer="done",
    )
    service.evaluate_agent(
        agent_name="agent_two",
        expected_answer="expected result",
        actual_answer="unrelated response",
    )

    summary = service.get_summary()

    assert summary.total == 2
    assert summary.passed + summary.failed + summary.partial == 2
    assert 0.0 <= summary.pass_rate <= 1.0
    assert 0.0 <= summary.average_score <= 1.0


def test_evaluation_service_returns_none_for_unknown_id():
    service = EvaluationService()

    assert service.get_result("unknown-id") is None