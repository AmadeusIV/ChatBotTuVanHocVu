from typing import Any

import pytest

from app.services.advisor.service import (
    INSUFFICIENT_EVIDENCE_MESSAGE,
    AcademicAdvisorService,
)
from app.services.advisor.errors import AdvisorRetrievalUnavailableError
from app.services.advisor.scope import AcademicScopePolicy
from app.services.embedding.errors import EmbeddingProviderError
from app.services.routing.models import QueryRoute
from app.services.structured.models import StructuredSourceMetadata
from app.services.structured.query_service import StructuredQueryResult
from app.services.vector_store.models import VectorSearchResult
from app.services.vector_store.errors import VectorStoreError


class FakeStructuredService:
    def __init__(self, result: StructuredQueryResult):
        self.result = result

    def query(self, query: str) -> StructuredQueryResult:
        return self.result


class FakeRetrievalService:
    def __init__(self, results: tuple[VectorSearchResult, ...] = ()):
        self.results = results
        self.questions: list[str] = []

    def search(self, query: str) -> tuple[VectorSearchResult, ...]:
        self.questions.append(query)
        return self.results


class FailingRetrievalService(FakeRetrievalService):
    def __init__(self, error: Exception | None = None):
        super().__init__()
        self.error = error or EmbeddingProviderError("raw provider details")

    def search(self, query: str) -> tuple[VectorSearchResult, ...]:
        raise self.error


class FakeGenerator:
    def __init__(self, answer: str = "Câu trả lời [Nguồn 1]."):
        self.answer = answer
        self.calls: list[dict[str, str]] = []

    def generate(self, *, question: str, evidence_context: str) -> str:
        self.calls.append({"question": question, "context": evidence_context})
        return self.answer


def _source(provenance: str = "official_document") -> StructuredSourceMetadata:
    return StructuredSourceMetadata(
        document_id="curriculum-k30",
        title="Chương trình đào tạo K30",
        program="Software Engineering",
        cohort="K30",
        provenance_type=provenance,
    )


def _structured(
    route: QueryRoute, data: dict[str, Any] | None = None
) -> StructuredQueryResult:
    return StructuredQueryResult(
        route=route,
        reason="test",
        normalized_query="test",
        data=data,
        sources=(_source("unverified" if route == QueryRoute.STRUCTURED_GRADING else "official_document"),)
        if data
        else (),
    )


def _rag_result(
    *, chunk_id: str = "chunk-1", page: int = 7, cohort: str | None = None
) -> VectorSearchResult:
    metadata: dict[str, str | int] = {
        "document_id": "academic-regulation",
        "title": "Quy chế đào tạo",
        "page_number": page,
        "provenance_type": "official_document",
    }
    if cohort is not None:
        metadata["cohort"] = cohort
    return VectorSearchResult(
        chunk_id=chunk_id,
        text="Sinh viên có điểm trung bình tích lũy toàn khóa từ 2,00 trở lên.",
        distance=0.1,
        relevance_score=0.9,
        metadata=metadata,
    )


def _service(
    result: StructuredQueryResult,
    *,
    retrieval: FakeRetrievalService | None = None,
    generator: FakeGenerator | None = None,
) -> tuple[AcademicAdvisorService, FakeRetrievalService, FakeGenerator]:
    retrieval = retrieval or FakeRetrievalService()
    generator = generator or FakeGenerator()
    return (
        AcademicAdvisorService(
            structured_query_service=FakeStructuredService(result),  # type: ignore[arg-type]
            retrieval_service=retrieval,  # type: ignore[arg-type]
            answer_generator=generator,
            scope_policy=AcademicScopePolicy(supported_cohort="K30"),
        ),
        retrieval,
        generator,
    )


def test_curriculum_branch_preserves_course_facts_without_llm() -> None:
    data = {
        "course_code": "71SEDE40064",
        "course_name": "Kiến trúc và thiết kế phần mềm",
        "semester": "Học kỳ 6",
        "credits": 3,
        "course_type": "Bắt buộc",
        "prerequisite_courses": ["71SEPR40012"],
        "prior_courses": ["71SERE40033", "71SESA30094"],
    }
    service, retrieval, generator = _service(
        _structured(QueryRoute.STRUCTURED_CURRICULUM, data)
    )

    result = service.answer("71SEDE40064 học trước môn nào?")

    for value in ("71SEDE40064", "Học kỳ 6", "3 tín chỉ", "71SEPR40012", "71SERE40033", "71SESA30094"):
        assert value in result.answer
    assert result.route == QueryRoute.STRUCTURED_CURRICULUM
    assert result.sources[0].document_id == "curriculum-k30"
    assert not retrieval.questions
    assert not generator.calls


def test_grading_branch_preserves_exact_conversion_and_warns_unverified() -> None:
    service, _, generator = _service(
        _structured(
            QueryRoute.STRUCTURED_GRADING,
            {"ten_point_score": "8.5", "letter_grade": "A", "four_point_score": "4.0"},
        )
    )

    result = service.answer("8.5 quy đổi sang thang 4 là bao nhiêu?")

    assert "8.5" in result.answer
    assert "A" in result.answer
    assert "4/4" in result.answer
    assert "chưa được xác minh" in result.answer
    assert result.sources[0].provenance_type == "unverified"
    assert not generator.calls


def test_unknown_structured_record_refuses_safely() -> None:
    service, _, generator = _service(
        _structured(QueryRoute.STRUCTURED_CURRICULUM)
    )

    result = service.answer("Môn 71XXXX không tồn tại")

    assert result.answer == INSUFFICIENT_EVIDENCE_MESSAGE
    assert result.sources == ()
    assert result.evidence_count == 0
    assert not generator.calls


def test_rag_branch_passes_context_and_deduplicates_sources() -> None:
    retrieval = FakeRetrievalService((_rag_result(), _rag_result(chunk_id="chunk-2")))
    service, _, generator = _service(
        _structured(QueryRoute.RAG_REGULATION), retrieval=retrieval
    )

    result = service.answer("GPA tích lũy để tốt nghiệp là bao nhiêu?")

    assert result.route == QueryRoute.RAG_REGULATION
    assert result.evidence_count == 2
    assert len(result.sources) == 1
    assert result.sources[0].page_number == 7
    assert "2,00" in generator.calls[0]["context"]
    assert "[Nguồn 1]" in generator.calls[0]["context"]


def test_rag_with_no_evidence_refuses_without_calling_llm() -> None:
    service, _, generator = _service(_structured(QueryRoute.RAG_REGULATION))

    result = service.answer("Điều kiện tốt nghiệp là gì?")

    assert result.answer == INSUFFICIENT_EVIDENCE_MESSAGE
    assert not generator.calls


def test_rag_current_information_marker_is_refused_when_not_in_evidence() -> None:
    retrieval = FakeRetrievalService((_rag_result(),))
    service, _, generator = _service(
        _structured(QueryRoute.RAG_REGULATION), retrieval=retrieval
    )

    result = service.answer("Hạn xét tốt nghiệp gần nhất trong năm nay là ngày nào?")

    assert result.answer == INSUFFICIENT_EVIDENCE_MESSAGE
    assert result.sources == ()
    assert not generator.calls


def test_unknown_route_refuses_without_retrieval_or_llm() -> None:
    service, retrieval, generator = _service(_structured(QueryRoute.UNKNOWN))

    result = service.answer("Thời tiết hôm nay thế nào?", include_debug=True)

    assert result.answer == INSUFFICIENT_EVIDENCE_MESSAGE
    assert result.debug is not None
    assert result.debug.sufficiency_reason == "unsupported_route"
    assert not retrieval.questions
    assert not generator.calls


@pytest.mark.parametrize("cohort", ["K29", "K31"])
def test_other_cohort_curriculum_query_is_refused(cohort: str) -> None:
    service, _, generator = _service(
        _structured(
            QueryRoute.STRUCTURED_CURRICULUM,
            {
                "course_code": "71SEDE40064",
                "course_name": "Kiến trúc và thiết kế phần mềm",
                "semester": "Học kỳ 6",
                "credits": 3,
                "course_type": "Bắt buộc",
            },
        )
    )

    result = service.answer(
        f"Môn Kiến trúc và thiết kế phần mềm của {cohort} có mấy tín chỉ?",
        include_debug=True,
    )

    assert result.answer == INSUFFICIENT_EVIDENCE_MESSAGE
    assert result.sources == ()
    assert result.debug is not None
    assert result.debug.sufficiency_reason is not None
    assert result.debug.sufficiency_reason.startswith("unsupported_curriculum_cohort")
    assert not generator.calls


@pytest.mark.parametrize(
    "question",
    [
        "Môn Kiến trúc và thiết kế phần mềm của K30 có mấy tín chỉ?",
        "Môn Kiến trúc và thiết kế phần mềm có mấy tín chỉ?",
    ],
)
def test_current_or_implicit_curriculum_cohort_is_allowed(question: str) -> None:
    service, _, _ = _service(
        _structured(
            QueryRoute.STRUCTURED_CURRICULUM,
            {
                "course_code": "71SEDE40064",
                "course_name": "Kiến trúc và thiết kế phần mềm",
                "semester": "Học kỳ 6",
                "credits": 3,
                "course_type": "Bắt buộc",
            },
        )
    )

    result = service.answer(question)

    assert result.answer != INSUFFICIENT_EVIDENCE_MESSAGE
    assert "3 tín chỉ" in result.answer


def test_general_regulation_allows_other_cohort_when_evidence_is_unrestricted() -> None:
    retrieval = FakeRetrievalService((_rag_result(),))
    service, _, generator = _service(
        _structured(QueryRoute.RAG_REGULATION), retrieval=retrieval
    )

    result = service.answer(
        "Sinh viên K29 cần điểm trung bình tích lũy toàn khóa từ bao nhiêu?"
    )

    assert result.answer != INSUFFICIENT_EVIDENCE_MESSAGE
    assert generator.calls


def test_conflicting_regulation_cohort_is_refused_conservatively() -> None:
    retrieval = FakeRetrievalService((_rag_result(cohort="K30"),))
    service, _, generator = _service(
        _structured(QueryRoute.RAG_REGULATION), retrieval=retrieval
    )

    result = service.answer(
        "Sinh viên K29 cần GPA bao nhiêu để tốt nghiệp?", include_debug=True
    )

    assert result.answer == INSUFFICIENT_EVIDENCE_MESSAGE
    assert result.sources == ()
    assert result.debug is not None
    assert result.debug.sufficiency_reason is not None
    assert result.debug.sufficiency_reason.startswith("conflicting_regulation_cohort")
    assert not generator.calls


def test_mixed_regulation_cohort_evidence_is_refused_conservatively() -> None:
    retrieval = FakeRetrievalService(
        (
            _rag_result(chunk_id="chunk-k29", cohort="K29"),
            _rag_result(chunk_id="chunk-k30", cohort="K30"),
        )
    )
    service, _, generator = _service(
        _structured(QueryRoute.RAG_REGULATION), retrieval=retrieval
    )

    result = service.answer("Sinh viên K29 có điểm trung bình tích lũy bao nhiêu?")

    assert result.answer == INSUFFICIENT_EVIDENCE_MESSAGE
    assert result.sources == ()
    assert not generator.calls


@pytest.mark.parametrize(
    ("unsafe_answer", "expected_reason"),
    [
        ("Điều kiện là 2,00.", "citation_validation_rejection"),
        ("Điều kiện là 2,00 [Nguồn 2].", "citation_validation_rejection"),
        (
            "First, I need to inspect the evidence. [Nguồn 1]",
            "response_cleanliness_rejection",
        ),
        ("Điều kiện là 6,9 [Nguồn 1].", "concrete_value_validation_rejection"),
        ("Xem https://example.invalid [Nguồn 1].", "response_cleanliness_rejection"),
    ],
)
def test_unsafe_rag_answer_falls_back_without_sources(
    unsafe_answer: str, expected_reason: str
) -> None:
    retrieval = FakeRetrievalService((_rag_result(),))
    service, _, generator = _service(
        _structured(QueryRoute.RAG_REGULATION),
        retrieval=retrieval,
        generator=FakeGenerator(unsafe_answer),
    )

    result = service.answer(
        "GPA tích lũy để tốt nghiệp là bao nhiêu?", include_debug=True
    )

    assert result.answer == INSUFFICIENT_EVIDENCE_MESSAGE
    assert result.sources == ()
    assert result.debug is not None
    assert result.debug.sufficiency_reason == expected_reason
    assert generator.calls


def test_embedding_provider_error_is_mapped_to_advisor_error() -> None:
    service, _, _ = _service(
        _structured(QueryRoute.RAG_REGULATION),
        retrieval=FailingRetrievalService(),
    )

    try:
        service.answer("Điều kiện tốt nghiệp là gì?")
    except AdvisorRetrievalUnavailableError as exc:
        assert "raw provider details" not in str(exc)
    else:
        raise AssertionError("Expected AdvisorRetrievalUnavailableError")


def test_vector_store_error_is_mapped_to_advisor_error() -> None:
    service, _, _ = _service(
        _structured(QueryRoute.RAG_REGULATION),
        retrieval=FailingRetrievalService(VectorStoreError("chroma internals")),
    )

    try:
        service.answer("Điều kiện tốt nghiệp là gì?")
    except AdvisorRetrievalUnavailableError as exc:
        assert "chroma internals" not in str(exc)
    else:
        raise AssertionError("Expected AdvisorRetrievalUnavailableError")
