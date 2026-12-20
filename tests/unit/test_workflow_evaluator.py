from src.evaluation.workflow_evaluator import WorkflowEvaluator
from src.evaluation.models import EvaluationStatus


def test_workflow_evaluation_passes():
    evaluator = WorkflowEvaluator()

    result = evaluator.evaluate(
        workflow_name="research_workflow",
        expected_steps=["research", "summarize", "review"],
        completed_steps=["research", "summarize", "review"],
        expected_output={"status": "complete"},
        actual_output={"status": "complete"},
    )

    assert result.status == EvaluationStatus.PASSED
    assert result.score == 1.0


def test_workflow_evaluation_detects_missing_step():
    evaluator = WorkflowEvaluator()

    result = evaluator.evaluate(
        workflow_name="research_workflow",
        expected_steps=["research", "summarize", "review"],
        completed_steps=["research", "summarize"],
    )

    assert result.status == EvaluationStatus.PARTIAL
    assert result.metrics[0].details["missing_steps"] == ["review"]


def test_workflow_evaluation_detects_incorrect_output():
    evaluator = WorkflowEvaluator()

    result = evaluator.evaluate(
        workflow_name="research_workflow",
        expected_steps=["research"],
        completed_steps=["research"],
        expected_output={"status": "complete"},
        actual_output={"status": "failed"},
    )

    assert result.status == EvaluationStatus.PARTIAL


def test_workflow_evaluation_with_no_expected_steps():
    evaluator = WorkflowEvaluator()

    result = evaluator.evaluate(
        workflow_name="empty_step_workflow",
        expected_steps=[],
        completed_steps=[],
    )

    assert result.score == 1.0
    assert result.status == EvaluationStatus.PASSED