import re
from dataclasses import dataclass

from src.qa.models import (
    QACriterionResult,
    QAIssue,
    QAIssueSeverity,
)


@dataclass(frozen=True)
class QACriterion:
    criterion_id: str
    name: str
    weight: float
    description: str


DEFAULT_CRITERIA = (
    QACriterion(
        criterion_id="non_empty",
        name="Output completeness",
        weight=0.25,
        description="The agent must provide a meaningful response.",
    ),
    QACriterion(
        criterion_id="task_relevance",
        name="Task relevance",
        weight=0.30,
        description="The output should address the user's task.",
    ),
    QACriterion(
        criterion_id="structure",
        name="Readable structure",
        weight=0.15,
        description="The output should be understandable and organized.",
    ),
    QACriterion(
        criterion_id="specificity",
        name="Specificity",
        weight=0.15,
        description="The output should include useful task-specific details.",
    ),
    QACriterion(
        criterion_id="uncertainty",
        name="Uncertainty handling",
        weight=0.15,
        description="The output should avoid unsupported certainty.",
    ),
)


def tokenize(text: str) -> set[str]:
    """Normalize text into lowercase words, excluding tokens shorter than 3 characters."""
    return {
        word
        for word in re.findall(r"\b[a-zA-Z0-9_]+\b", text.lower())
        if len(word) > 2
    }


def evaluate_criteria(
    task: str,
    output: str,
) -> tuple[list[QACriterionResult], list[QAIssue]]:
    """Run deterministic quality checks against an agent output."""

    task_words = tokenize(task)
    output_words = tokenize(output)

    results: list[QACriterionResult] = []
    issues: list[QAIssue] = []

    # 1. Output completeness
    meaningful_words = len(output_words)
    completeness_score = (
        100.0 if meaningful_words >= 10
        else 60.0 if meaningful_words >= 4
        else 0.0
    )

    results.append(
        QACriterionResult(
            criterion_id="non_empty",
            criterion_name="Output completeness",
            passed=completeness_score >= 60,
            score=completeness_score,
            weight=0.25,
            explanation=(
                f"Output contains {meaningful_words} distinct words."
            ),
        )
    )

    if completeness_score < 60:
        issues.append(
            QAIssue(
                criterion_id="non_empty",
                severity=QAIssueSeverity.HIGH,
                description="The agent output is too short or empty.",
                recommendation=(
                    "Provide a complete answer that addresses the task."
                ),
            )
        )

    # 2. Task relevance
    overlap = (
        len(task_words & output_words) / len(task_words)
        if task_words
        else 1.0
    )

    relevance_score = min(100.0, overlap * 200)

    results.append(
        QACriterionResult(
            criterion_id="task_relevance",
            criterion_name="Task relevance",
            passed=relevance_score >= 40,
            score=relevance_score,
            weight=0.30,
            explanation=(
                f"Task keyword coverage is {overlap:.0%}."
            ),
        )
    )

    if relevance_score < 40:
        issues.append(
            QAIssue(
                criterion_id="task_relevance",
                severity=QAIssueSeverity.HIGH,
                description="The output may not address the requested task.",
                recommendation=(
                    "Revisit the task and directly answer its requirements."
                ),
            )
        )

    # 3. Readable structure
    has_structure = (
        "\n" in output
        or any(marker in output for marker in ("-", "*", "1.", "##"))
    )

    structure_score = 100.0 if has_structure else 70.0

    results.append(
        QACriterionResult(
            criterion_id="structure",
            criterion_name="Readable structure",
            passed=True,
            score=structure_score,
            weight=0.15,
            explanation=(
                "Structured formatting detected."
                if has_structure
                else "Plain-text output; still readable."
            ),
        )
    )

    # 4. Specificity
    specificity_score = (
        100.0 if len(output_words) >= 30
        else 75.0 if len(output_words) >= 12
        else 40.0
    )

    results.append(
        QACriterionResult(
            criterion_id="specificity",
            criterion_name="Specificity",
            passed=specificity_score >= 60,
            score=specificity_score,
            weight=0.15,
            explanation=(
                f"Output contains {len(output_words)} distinct words."
            ),
        )
    )

    if specificity_score < 60:
        issues.append(
            QAIssue(
                criterion_id="specificity",
                severity=QAIssueSeverity.MEDIUM,
                description="The output lacks useful detail.",
                recommendation=(
                    "Add explanations, examples, or concrete next steps."
                ),
            )
        )

    # 5. Uncertainty handling
    uncertainty_phrases = (
        "i am not sure",
        "cannot verify",
        "may be",
        "might be",
        "unknown",
        "not provided",
        "insufficient information",
    )

    contains_uncertainty = any(
        phrase in output.lower()
        for phrase in uncertainty_phrases
    )

    uncertainty_score = 100.0 if contains_uncertainty else 80.0

    results.append(
        QACriterionResult(
            criterion_id="uncertainty",
            criterion_name="Uncertainty handling",
            passed=True,
            score=uncertainty_score,
            weight=0.15,
            explanation=(
                "Explicit uncertainty language detected."
                if contains_uncertainty
                else "No explicit uncertainty markers detected."
            ),
        )
    )

    return results, issues