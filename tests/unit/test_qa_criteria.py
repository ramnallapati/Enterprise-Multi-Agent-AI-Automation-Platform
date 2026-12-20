from src.qa.criteria import (
    DEFAULT_CRITERIA,
    evaluate_criteria,
    tokenize,
)


def test_tokenize_normalizes_words():
    assert tokenize("AI Automation improves WORKFLOW") == {
        "automation",
        "improves",
        "workflow",
    }


def test_default_criteria_weights_sum_to_one():
    assert sum(
        criterion.weight for criterion in DEFAULT_CRITERIA
    ) == 1.0


def test_good_output_has_no_high_severity_issues():
    task = "Explain AI automation benefits for enterprise workflows."

    output = """
    AI automation improves enterprise workflows by reducing repetitive
    tasks and improving operational efficiency.

    Key benefits:
    - Faster processing.
    - Reduced manual effort.
    - Better workflow consistency.
    """

    results, issues = evaluate_criteria(task, output)

    assert len(results) == 5
    assert all(result.score >= 0 for result in results)
    assert not any(
        issue.severity.value in {"high", "critical"}
        for issue in issues
    )


def test_empty_output_creates_completeness_issue():
    results, issues = evaluate_criteria(
        "Explain AI automation",
        "",
    )

    assert results[0].passed is False
    assert any(
        issue.criterion_id == "non_empty"
        for issue in issues
    )


def test_irrelevant_output_creates_relevance_issue():
    _, issues = evaluate_criteria(
        "Explain enterprise AI automation",
        "Bananas grow in tropical climates and require warm weather.",
    )

    assert any(
        issue.criterion_id == "task_relevance"
        for issue in issues
    )