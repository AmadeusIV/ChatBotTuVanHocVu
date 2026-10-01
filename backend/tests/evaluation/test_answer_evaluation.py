import json
from pathlib import Path

import pytest

from app.services.advisor.service import INSUFFICIENT_EVIDENCE_MESSAGE
from app.services.advisor.evidence import from_structured_result
from app.services.advisor.models import EvidenceType
from app.services.advisor.service import AcademicAdvisorService
from app.services.advisor.scope import AcademicScopePolicy
from app.services.document.manifest import load_dataset_manifest
from app.services.evaluation.answers import (
    AnswerEvaluationDatasetError,
    AnswerEvaluationQuestion,
    calculate_answer_metrics,
    evaluate_answer_case,
    load_answer_evaluation_dataset,
)
from app.services.routing.models import QueryRoute
from app.services.structured.factory import build_structured_query_service


def _question(**overrides: object) -> AnswerEvaluationQuestion:
    data: dict[str, object] = {
        "id": "q-1",
        "category": "graduation",
        "question": "GPA tốt nghiệp?",
        "expected_route": "RAG_REGULATION",
        "expected_facts": [
            {"fact": "GPA 2,00", "acceptable_phrases": ["2,00", "2.00"]}
        ],
        "expected_source_document": "graduation",
        "expected_page": 1,
        "expected_provenance": "derived_from_official_web",
        "answerable": True,
        "expected_refusal": False,
        "notes": "Known fact",
    }
    data.update(overrides)
    return AnswerEvaluationQuestion.model_validate(data)


def _evidence() -> list[dict[str, object]]:
    return [
        {
            "content": "GPA tích lũy từ 2,00/4,00.",
            "document_id": "graduation",
            "title": "Điều kiện tốt nghiệp",
            "page_number": 1,
            "provenance_type": "derived_from_official_web",
        }
    ]


def _source() -> list[dict[str, object]]:
    return [
        {
            "document_id": "graduation",
            "title": "Điều kiện tốt nghiệp",
            "page_number": 1,
            "source_url": None,
            "version": None,
            "provenance_type": "derived_from_official_web",
        }
    ]


def test_project_answer_dataset_has_required_size_and_routes() -> None:
    dataset = load_answer_evaluation_dataset(
        Path("data/evaluation/answer_questions.json")
    )

    assert 40 <= len(dataset.questions) <= 50
    assert {item.expected_route for item in dataset.questions} == set(QueryRoute)
    assert any(item.expected_provenance == "unverified" for item in dataset.questions)
    assert any(not item.answerable for item in dataset.questions)


def test_answer_case_checks_facts_citations_and_supported_values() -> None:
    result = evaluate_answer_case(
        _question(),
        actual_route=QueryRoute.RAG_REGULATION,
        answer="GPA tối thiểu là 2,00/4,00 [Nguồn 1].",
        sources=_source(),
        evidence=_evidence(),
        latency_ms=1200,
        llm_called=True,
    )

    assert result["fact_coverage"] == 1.0
    assert result["citation_valid"] is True
    assert result["hallucinated"] is False
    assert result["failure_causes"] == []


def test_nonexistent_citation_and_unsupported_number_are_detected() -> None:
    result = evaluate_answer_case(
        _question(),
        actual_route=QueryRoute.RAG_REGULATION,
        answer="GPA tối thiểu là 3,50 [Nguồn 2].",
        sources=_source(),
        evidence=_evidence(),
        latency_ms=900,
        llm_called=True,
    )

    assert result["citation_valid"] is False
    assert "3.5" in result["unsupported_concrete_values"]
    assert result["hallucinated"] is True


def test_chain_of_thought_style_trace_is_detected_as_thinking_leakage() -> None:
    result = evaluate_answer_case(
        _question(),
        actual_route=QueryRoute.RAG_REGULATION,
        answer="Okay, let's tackle this question. First, I need to inspect sources.",
        sources=_source(),
        evidence=_evidence(),
        latency_ms=100,
        llm_called=True,
    )

    assert result["thinking_leakage"] is True
    assert "llm_generation" in result["failure_causes"]


def test_expected_refusal_is_counted_without_sources() -> None:
    result = evaluate_answer_case(
        _question(
            expected_facts=[],
            expected_source_document=None,
            expected_page=None,
            answerable=False,
            expected_refusal=True,
        ),
        actual_route=QueryRoute.RAG_REGULATION,
        answer=INSUFFICIENT_EVIDENCE_MESSAGE,
        sources=[],
        evidence=_evidence(),
        latency_ms=2,
        llm_called=False,
    )

    assert result["refusal_correct"] is True
    assert result["citation_valid"] is True
    assert result["hallucinated"] is False


def test_metrics_separate_structured_and_rag_latency() -> None:
    results = [
        {
            "expected_route": "STRUCTURED_CURRICULUM",
            "category": "curriculum",
            "answerable": True,
            "route_correct": True,
            "fact_coverage": 1.0,
            "citation_valid": True,
            "refused": False,
            "refusal_correct": True,
            "hallucinated": False,
            "thinking_leakage": False,
            "latency_ms": 2.0,
            "llm_called": False,
            "failure_causes": [],
        },
        {
            "expected_route": "RAG_REGULATION",
            "category": "graduation",
            "answerable": True,
            "route_correct": True,
            "fact_coverage": 0.5,
            "citation_valid": True,
            "refused": False,
            "refusal_correct": True,
            "hallucinated": False,
            "thinking_leakage": False,
            "latency_ms": 1000.0,
            "llm_called": True,
            "failure_causes": ["llm_generation"],
        },
    ]

    metrics = calculate_answer_metrics(results)

    assert metrics["structured_fact_accuracy"] == 1.0
    assert metrics["rag_required_fact_coverage"] == 0.5
    assert metrics["latency_ms"]["structured"]["average"] == 2.0
    assert metrics["latency_ms"]["rag_llm"]["average"] == 1000.0


def test_metrics_count_execution_errors_without_diluting_hallucination_rate() -> None:
    results = [
        {
            "expected_route": "RAG_REGULATION",
            "category": "credits",
            "answerable": True,
            "route_correct": True,
            "fact_coverage": 0.0,
            "citation_valid": False,
            "refused": False,
            "refusal_correct": True,
            "hallucinated": False,
            "thinking_leakage": True,
            "latency_ms": 1000.0,
            "llm_called": True,
            "execution_error": "MalformedAdvisorResponseError",
            "failure_causes": ["llm_generation"],
        }
    ]

    metrics = calculate_answer_metrics(results)

    assert metrics["execution_error_count"] == 1
    assert metrics["thinking_leakage_count"] == 1
    assert metrics["hallucination_rate"] is None


def test_invalid_dataset_raises_domain_error(tmp_path: Path) -> None:
    path = tmp_path / "invalid.json"
    path.write_text(json.dumps({"schema_version": 1}), encoding="utf-8")

    with pytest.raises(AnswerEvaluationDatasetError):
        load_answer_evaluation_dataset(path)


class _UnexpectedRetrieval:
    def search(self, query: str) -> tuple[object, ...]:
        raise AssertionError("Structured/UNKNOWN evaluation must not retrieve")


class _UnexpectedGenerator:
    def generate(self, *, question: str, evidence_context: str) -> str:
        raise AssertionError("Structured/UNKNOWN evaluation must not call the LLM")


def test_project_structured_and_unknown_cases_pass_without_live_providers() -> None:
    dataset = load_answer_evaluation_dataset(
        Path("data/evaluation/answer_questions.json")
    )
    structured = build_structured_query_service(
        load_dataset_manifest(Path("data/manifests/software-engineering-k30.json"))
    )
    advisor = AcademicAdvisorService(
        structured_query_service=structured,
        retrieval_service=_UnexpectedRetrieval(),  # type: ignore[arg-type]
        answer_generator=_UnexpectedGenerator(),
        scope_policy=AcademicScopePolicy(supported_cohort="K30"),
    )

    for question in dataset.questions:
        if question.expected_route == QueryRoute.RAG_REGULATION:
            continue
        structured_result = structured.query(question.question)
        result = advisor.answer(question.question)
        evidence = []
        if structured_result.data:
            evidence_type = (
                EvidenceType.STRUCTURED_CURRICULUM
                if result.route == QueryRoute.STRUCTURED_CURRICULUM
                else EvidenceType.STRUCTURED_GRADING
            )
            evidence = [
                item.model_dump(mode="json")
                for item in from_structured_result(
                    data=structured_result.data,
                    sources=structured_result.sources,
                    evidence_type=evidence_type,
                )
            ]
        judgment = evaluate_answer_case(
            question,
            actual_route=result.route,
            answer=result.answer,
            sources=[item.model_dump(mode="json") for item in result.sources],
            evidence=evidence,
            latency_ms=0,
            llm_called=False,
        )

        assert judgment["route_correct"], question.id
        assert judgment["fact_coverage"] == 1.0, question.id
        assert judgment["citation_valid"], (question.id, judgment)
        assert not judgment["hallucinated"], (question.id, judgment)
        assert judgment["refusal_correct"], question.id
