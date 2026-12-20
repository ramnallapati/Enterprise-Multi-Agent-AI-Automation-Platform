"""Reusable evaluation metrics."""

from __future__ import annotations

import re
from collections import Counter
from typing import Iterable


def normalize_text(value: str) -> str:
    """Normalize text for comparison."""
    value = value.lower().strip()
    value = re.sub(r"\s+", " ", value)
    value = re.sub(r"[^\w\s]", "", value)
    return value


def exact_match_score(expected: str, actual: str) -> float:
    """Return 1.0 for normalized exact matches, otherwise 0.0."""
    return float(normalize_text(expected) == normalize_text(actual))


def token_precision_recall_f1(
    expected: str,
    actual: str,
) -> tuple[float, float, float]:
    """Calculate token-overlap precision, recall and F1."""
    expected_tokens = normalize_text(expected).split()
    actual_tokens = normalize_text(actual).split()

    if not expected_tokens and not actual_tokens:
        return 1.0, 1.0, 1.0

    if not expected_tokens or not actual_tokens:
        return 0.0, 0.0, 0.0

    expected_counts = Counter(expected_tokens)
    actual_counts = Counter(actual_tokens)
    overlap = sum((expected_counts & actual_counts).values())

    precision = overlap / len(actual_tokens)
    recall = overlap / len(expected_tokens)

    if precision + recall == 0:
        f1 = 0.0
    else:
        f1 = 2 * precision * recall / (precision + recall)

    return precision, recall, f1


def keyword_coverage(
    text: str,
    required_keywords: Iterable[str],
) -> float:
    """Measure the proportion of required keywords present."""
    keywords = [item for item in required_keywords if item.strip()]

    if not keywords:
        return 1.0

    normalized = normalize_text(text)
    matched = sum(
        1 for keyword in keywords
        if normalize_text(keyword) in normalized
    )
    return matched / len(keywords)


def calculate_weighted_score(
    scores: dict[str, float],
    weights: dict[str, float] | None = None,
) -> float:
    """Calculate a weighted score between 0 and 1."""
    if not scores:
        return 0.0

    if weights is None:
        return sum(scores.values()) / len(scores)

    active_weights = {
        name: max(0.0, float(weights.get(name, 0.0)))
        for name in scores
    }
    total_weight = sum(active_weights.values())

    if total_weight == 0:
        return sum(scores.values()) / len(scores)

    return sum(
        scores[name] * active_weights[name]
        for name in scores
    ) / total_weight


def latency_score(
    latency_ms: float,
    target_ms: float,
) -> float:
    """Score latency against a target; lower latency is better."""
    if latency_ms < 0 or target_ms <= 0:
        raise ValueError("Latency must be non-negative and target positive.")

    return min(1.0, target_ms / max(latency_ms, 1.0))


def success_rate(successful: int, total: int) -> float:
    """Calculate a success rate."""
    if total < 0 or successful < 0 or successful > total:
        raise ValueError("Invalid success and total counts.")

    if total == 0:
        return 0.0

    return successful / total