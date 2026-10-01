from decimal import Decimal
from typing import Any

from app.services.advisor.evidence import (
    citations_from_evidence,
    format_evidence_context,
    from_structured_result,
    from_vector_results,
)
from app.services.advisor.errors import (
    AdvisorRetrievalUnavailableError,
    MalformedAdvisorResponseError,
)
from app.services.advisor.generation import AnswerGenerator
from app.services.advisor.models import (
    AdvisorAnswer,
    AdvisorDebugMetadata,
    EvidenceItem,
    EvidenceType,
)
from app.services.advisor.sufficiency import BaselineEvidenceSufficiencyPolicy
from app.services.advisor.scope import AcademicScopePolicy
from app.services.advisor.validation import validate_rag_answer
from app.services.retrieval.service import SimilaritySearchService
from app.services.embedding.errors import EmbeddingError
from app.services.routing.models import QueryRoute
from app.services.structured.query_service import StructuredAcademicQueryService
from app.services.vector_store.errors import VectorStoreError


INSUFFICIENT_EVIDENCE_MESSAGE = (
    "Hiện tại tôi chưa tìm thấy đủ thông tin trong dữ liệu học vụ đã được xác minh "
    "để trả lời chính xác câu hỏi này."
)


class AcademicAdvisorService:
    """Stateless orchestration across structured lookup, retrieval and generation."""

    def __init__(
        self,
        *,
        structured_query_service: StructuredAcademicQueryService,
        retrieval_service: SimilaritySearchService,
        answer_generator: AnswerGenerator,
        scope_policy: AcademicScopePolicy,
        sufficiency_policy: BaselineEvidenceSufficiencyPolicy | None = None,
    ) -> None:
        self._structured = structured_query_service
        self._retrieval = retrieval_service
        self._generator = answer_generator
        self._sufficiency = sufficiency_policy or BaselineEvidenceSufficiencyPolicy()
        self._scope = scope_policy

    def answer(self, question: str, *, include_debug: bool = False) -> AdvisorAnswer:
        structured_result = self._structured.query(question)
        route = structured_result.route
        if route == QueryRoute.UNKNOWN:
            return self._fallback(
                route=route,
                route_reason=structured_result.reason,
                sufficiency_reason="unsupported_route",
                include_debug=include_debug,
            )
        if route in (
            QueryRoute.STRUCTURED_CURRICULUM,
            QueryRoute.STRUCTURED_GRADING,
        ):
            if route == QueryRoute.STRUCTURED_CURRICULUM:
                scope = self._scope.evaluate_curriculum(question)
                if not scope.allowed:
                    return self._fallback(
                        route=route,
                        route_reason=structured_result.reason,
                        sufficiency_reason=scope.reason,
                        include_debug=include_debug,
                    )
            if not structured_result.data:
                return self._fallback(
                    route=route,
                    route_reason=structured_result.reason,
                    sufficiency_reason="structured_record_not_found",
                    include_debug=include_debug,
                )
            evidence_type = (
                EvidenceType.STRUCTURED_CURRICULUM
                if route == QueryRoute.STRUCTURED_CURRICULUM
                else EvidenceType.STRUCTURED_GRADING
            )
            evidence = from_structured_result(
                data=structured_result.data,
                sources=structured_result.sources,
                evidence_type=evidence_type,
            )
            return AdvisorAnswer(
                answer=_render_structured_answer(route, structured_result.data, evidence),
                route=route,
                sources=citations_from_evidence(evidence),
                evidence_count=len(evidence),
                debug=(
                    AdvisorDebugMetadata(route_reason=structured_result.reason)
                    if include_debug
                    else None
                ),
            )

        try:
            search_results = self._retrieval.search(question)
        except (EmbeddingError, VectorStoreError) as exc:
            raise AdvisorRetrievalUnavailableError(
                "Không thể truy xuất dữ liệu học vụ cục bộ."
            ) from exc
        evidence = from_vector_results(search_results)
        scope = self._scope.evaluate_regulation(question, evidence)
        if not scope.allowed:
            return self._fallback(
                route=route,
                route_reason=structured_result.reason,
                sufficiency_reason=scope.reason,
                include_debug=include_debug,
                evidence=evidence,
            )
        sufficiency = self._sufficiency.evaluate(question, evidence)
        if not sufficiency.sufficient:
            return self._fallback(
                route=route,
                route_reason=structured_result.reason,
                sufficiency_reason=sufficiency.reason,
                include_debug=include_debug,
                evidence=evidence,
            )
        try:
            answer = self._generator.generate(
                question=question,
                evidence_context=format_evidence_context(evidence),
            )
            validate_rag_answer(answer, evidence)
        except MalformedAdvisorResponseError as exc:
            return self._fallback(
                route=route,
                route_reason=structured_result.reason,
                sufficiency_reason=exc.failure_code,
                include_debug=include_debug,
                evidence=evidence,
            )
        return AdvisorAnswer(
            answer=answer,
            route=route,
            sources=citations_from_evidence(evidence),
            evidence_count=len(evidence),
            debug=(
                AdvisorDebugMetadata(
                    route_reason=structured_result.reason,
                    retrieval_scores=tuple(
                        item.relevance_score
                        for item in evidence
                        if item.relevance_score is not None
                    ),
                    sufficiency_reason=sufficiency.reason,
                )
                if include_debug
                else None
            ),
        )

    @staticmethod
    def _fallback(
        *,
        route: QueryRoute,
        route_reason: str,
        sufficiency_reason: str,
        include_debug: bool,
        evidence: tuple[EvidenceItem, ...] = (),
    ) -> AdvisorAnswer:
        return AdvisorAnswer(
            answer=INSUFFICIENT_EVIDENCE_MESSAGE,
            route=route,
            sources=(),
            evidence_count=len(evidence),
            debug=(
                AdvisorDebugMetadata(
                    route_reason=route_reason,
                    retrieval_scores=tuple(
                        item.relevance_score
                        for item in evidence
                        if item.relevance_score is not None
                    ),
                    sufficiency_reason=sufficiency_reason,
                )
                if include_debug
                else None
            ),
        )


def _render_structured_answer(
    route: QueryRoute, data: dict[str, Any], evidence: tuple[EvidenceItem, ...]
) -> str:
    source_label = " [Nguồn 1]" if evidence and evidence[0].document_id else ""
    if route == QueryRoute.STRUCTURED_CURRICULUM:
        answer = (
            f"{data['course_name']} ({data['course_code']}) thuộc {data['semester']}, "
            f"có {data['credits']} tín chỉ và là học phần {data['course_type']}."
        )
        prerequisites = data.get("prerequisite_courses") or []
        prior_courses = data.get("prior_courses") or []
        if prerequisites:
            answer += f" Học phần tiên quyết: {', '.join(prerequisites)}."
        if prior_courses:
            answer += f" Học phần học trước: {', '.join(prior_courses)}."
        if data.get("elective_group"):
            answer += f" Nhóm tự chọn: {data['elective_group']}."
        return answer + source_label
    if "ten_point_score" in data:
        answer = (
            f"Điểm {_decimal_text(data['ten_point_score'])} theo thang 10 tương ứng "
            f"điểm chữ {data['letter_grade']} và "
            f"{_decimal_text(data['four_point_score'])}/4."
        )
    elif "conversions" in data:
        conversions = ", ".join(
            f"{_decimal_text(item['ten_point_score'])}/10 = "
            f"{_decimal_text(item['four_point_score'])}/4"
            for item in data["conversions"]
        )
        answer = f"Điểm chữ {data['letter_grade']} có các mức quy đổi: {conversions}."
    else:
        rows = "; ".join(
            f"{_decimal_text(item['ten_point_score'])}/10 → {item['letter_grade']} "
            f"({_decimal_text(item['four_point_score'])}/4)"
            for item in data["bands"]
        )
        answer = f"Bảng quy đổi hiện có: {rows}."
    if evidence and evidence[0].provenance_type == "unverified":
        answer += " Lưu ý: nguồn bảng quy đổi hiện chưa được xác minh độc lập."
    return answer + source_label


def _decimal_text(value: object) -> str:
    decimal_value = Decimal(str(value))
    return format(decimal_value.normalize(), "f")
