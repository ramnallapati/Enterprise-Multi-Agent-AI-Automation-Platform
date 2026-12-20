"""Export evaluation results as JSON and CSV reports."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Iterable

from src.evaluation.models import EvaluationResult, EvaluationSummary


class EvaluationReportGenerator:
    """Generate machine-readable evaluation reports."""

    @staticmethod
    def _ensure_parent(path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)

    def export_json(
        self,
        results: Iterable[EvaluationResult],
        output_path: str | Path,
        summary: EvaluationSummary | None = None,
    ) -> Path:
        path = Path(output_path)
        self._ensure_parent(path)

        payload = {
            "summary": (
                summary.model_dump(mode="json")
                if summary is not None
                else None
            ),
            "results": [
                result.model_dump(mode="json")
                for result in results
            ],
        }

        path.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        return path

    def export_csv(
        self,
        results: Iterable[EvaluationResult],
        output_path: str | Path,
    ) -> Path:
        path = Path(output_path)
        self._ensure_parent(path)

        fieldnames = [
            "evaluation_id",
            "category",
            "target",
            "status",
            "score",
            "created_at",
            "metric_scores",
            "errors",
        ]

        with path.open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=fieldnames)
            writer.writeheader()

            for result in results:
                writer.writerow(
                    {
                        "evaluation_id": result.evaluation_id,
                        "category": result.category,
                        "target": result.target,
                        "status": result.status,
                        "score": result.score,
                        "created_at": result.created_at.isoformat(),
                        "metric_scores": json.dumps(
                            {
                                metric.name: metric.score
                                for metric in result.metrics
                            }
                        ),
                        "errors": json.dumps(result.errors),
                    }
                )

        return path