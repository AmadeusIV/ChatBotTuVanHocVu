import json
from pathlib import Path

import pytest

from app.services.evaluation.retrieval import (
    EvaluationDatasetError,
    EvaluationQuestion,
    evaluate_ranked_results,
    judge_result,
    load_retrieval_evaluation_dataset,
)
from app.services.vector_store.models import VectorSearchResult


def _question(**overrides: object) -> EvaluationQuestion:
    values: dict[str, object] = {
        "id": "q-01",
        "category": "gpa_grading",
        "question": "GPA tối thiểu là bao nhiêu?",
        "expected_document": "grading",
        "expected_page": 2,
        "expected_keywords": ["GPA tích lũy ≥ 2,00"],
        "answerable": True,
    }
    values.update(overrides)
    return EvaluationQuestion.model_validate(values)


def _result(
    *,
    document_id: str = "grading",
    page: int = 2,
    text: str = "GPA   TÍCH LŨY ≥ 2,00 theo thang điểm 4.",
) -> VectorSearchResult:
    return VectorSearchResult(
        chunk_id="chunk-1",
        text=text,
        distance=0.1,
        relevance_score=0.9,
        metadata={"document_id": document_id, "page_number": page},
    )


def test_loads_project_evaluation_dataset() -> None:
    path = Path("data/evaluation/retrieval_questions.json")

    dataset = load_retrieval_evaluation_dataset(path)

    assert len(dataset.questions) == 40
    assert sum(question.answerable for question in dataset.questions) == 35
    assert len({question.category for question in dataset.questions}) == 10


def test_relevance_requires_document_page_and_evidence_phrase() -> None:
    question = _question()

    relevant = judge_result(question, _result())
    wrong_page = judge_result(question, _result(page=3))
    wrong_document = judge_result(question, _result(document_id="other"))

    assert relevant["relevant"] is True
    assert relevant["matched_keywords"] == ("GPA tích lũy ≥ 2,00",)
    assert wrong_page["relevant"] is False
    assert wrong_document["relevant"] is False


def test_unanswerable_result_is_never_marked_relevant() -> None:
    question = _question(
        answerable=False,
        expected_document=None,
        expected_page=None,
        expected_keywords=[],
    )

    judgment = judge_result(question, _result())

    assert judgment["relevant"] is False


def test_metrics_exclude_unanswerable_questions() -> None:
    evaluated = [
        {
            "category": "gpa_grading",
            "answerable": True,
            "expected_keywords": ["fact-a", "fact-b"],
            "results": [
                {
                    "relevant": False,
                    "document_match": False,
                    "page_match": True,
                    "matched_keywords": [],
                },
                {
                    "relevant": True,
                    "document_match": True,
                    "page_match": True,
                    "matched_keywords": ["fact-a", "fact-b"],
                },
            ],
        },
        {
            "category": "gpa_grading",
            "answerable": False,
            "expected_keywords": [],
            "results": [
                {
                    "relevant": False,
                    "document_match": False,
                    "page_match": True,
                    "matched_keywords": [],
                }
            ],
        },
    ]

    metrics = evaluate_ranked_results(evaluated)

    assert metrics["answerable_question_count"] == 1
    assert metrics["unanswerable_question_count"] == 1
    assert metrics["hit_at_1"] == 0.0
    assert metrics["hit_at_3"] == 1.0
    assert metrics["mrr"] == 0.5
    assert metrics["precision_at_3"] == pytest.approx(1 / 3, abs=1e-6)
    assert metrics["fact_recall_at_3"] == 1.0


def test_invalid_dataset_is_reported_with_domain_error(tmp_path: Path) -> None:
    path = tmp_path / "invalid.json"
    path.write_text(json.dumps({"schema_version": 1}), encoding="utf-8")

    with pytest.raises(EvaluationDatasetError):
        load_retrieval_evaluation_dataset(path)
