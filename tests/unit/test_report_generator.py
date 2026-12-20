import json

from src.evaluation.evaluation_service import EvaluationService
from src.evaluation.report_generator import EvaluationReportGenerator


def create_results():
    service = EvaluationService()

    service.evaluate_agent(
        agent_name="research_agent",
        expected_answer="Research completed",
        actual_answer="Research completed",
    )

    return service.list_results(), service.get_summary()


def test_export_json_report(tmp_path):
    results, summary = create_results()
    generator = EvaluationReportGenerator()

    output = generator.export_json(
        results,
        tmp_path / "reports" / "evaluation.json",
        summary,
    )

    assert output.exists()

    payload = json.loads(output.read_text(encoding="utf-8"))

    assert len(payload["results"]) == 1
    assert payload["summary"]["total"] == 1


def test_export_csv_report(tmp_path):
    results, _ = create_results()
    generator = EvaluationReportGenerator()

    output = generator.export_csv(
        results,
        tmp_path / "evaluation.csv",
    )

    content = output.read_text(encoding="utf-8")

    assert "evaluation_id" in content
    assert "research_agent" in content