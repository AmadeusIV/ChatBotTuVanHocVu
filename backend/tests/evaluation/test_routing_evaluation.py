from pathlib import Path

from app.services.evaluation.routing import (
    calculate_routing_metrics,
    load_routing_evaluation_dataset,
)


def test_project_routing_dataset_has_requested_coverage() -> None:
    dataset = load_routing_evaluation_dataset(
        Path("data/evaluation/routing_questions.json")
    )

    assert len(dataset.questions) == 36
    assert {question.expected_route.value for question in dataset.questions} == {
        "STRUCTURED_CURRICULUM",
        "STRUCTURED_GRADING",
        "RAG_REGULATION",
        "UNKNOWN",
    }


def test_routing_metrics_include_accuracy_and_confusion() -> None:
    metrics = calculate_routing_metrics(
        [
            {
                "expected_route": "STRUCTURED_CURRICULUM",
                "actual_route": "STRUCTURED_CURRICULUM",
                "correct": True,
            },
            {
                "expected_route": "RAG_REGULATION",
                "actual_route": "UNKNOWN",
                "correct": False,
            },
        ]
    )

    assert metrics["total_questions"] == 2
    assert metrics["correct_routes"] == 1
    assert metrics["incorrect_routes"] == 1
    assert metrics["routing_accuracy"] == 0.5
    assert (
        metrics["confusion_by_expected_route"]["RAG_REGULATION"]["UNKNOWN"]
        == 1
    )
