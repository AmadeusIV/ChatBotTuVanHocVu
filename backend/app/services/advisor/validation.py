import re
from decimal import Decimal, InvalidOperation

from app.services.advisor.errors import (
    CitationValidationError,
    ConcreteValueValidationError,
    ResponseCleanlinessError,
)
from app.services.advisor.evidence import citations_from_evidence
from app.services.advisor.models import EvidenceItem


CITATION_PATTERN = re.compile(r"\[Nguồn\s+(\d+)\]", re.IGNORECASE)
COURSE_CODE_PATTERN = re.compile(r"\b\d{2}[A-Z]{2,6}\d{4,6}\b", re.IGNORECASE)
CONCRETE_VALUE_PATTERN = re.compile(
    r"(?<![\w])\d+(?:[.,]\d+)?(?:\s*/\s*\d+(?:[.,]\d+)?)?(?:\s*%)?(?![\w])"
)
UNSAFE_RESPONSE_MARKERS = (
    "<think>",
    "</think>",
    "first, i need",
    "let's analyze",
    "okay, let's",
    "let me check",
    "system prompt",
    "quy tắc bắt buộc:",
    "bạn là trợ lý tư vấn học vụ",
    "câu hỏi của sinh viên:",
    "bằng chứng được cung cấp:",
    "evidence_context",
    "route_reason",
    "retrieval_scores",
    "document_id=",
    "metadata:",
    "provenance=",
)


def ensure_response_clean(answer: str) -> None:
    normalized = answer.casefold()
    if any(marker.casefold() in normalized for marker in UNSAFE_RESPONSE_MARKERS):
        raise ResponseCleanlinessError(
            "Mô hình ngôn ngữ trả về nội dung nội bộ không an toàn."
        )
    if "http://" in normalized or "https://" in normalized:
        raise ResponseCleanlinessError(
            "Mô hình ngôn ngữ tự tạo thông tin nguồn thay vì dùng nhãn nguồn."
        )


def validate_rag_answer(answer: str, evidence: tuple[EvidenceItem, ...]) -> None:
    """Validate final RAG text before deterministic source metadata is attached."""
    ensure_response_clean(answer)
    citations = citations_from_evidence(evidence)
    references = [int(value) for value in CITATION_PATTERN.findall(answer)]
    if not references:
        raise CitationValidationError(
            "Câu trả lời RAG không chứa nhãn nguồn hợp lệ."
        )
    if any(reference < 1 or reference > len(citations) for reference in references):
        raise CitationValidationError(
            "Câu trả lời RAG tham chiếu nguồn không tồn tại."
        )
    for reference in references:
        source = citations[reference - 1]
        if not (source.document_id or source.title or source.source_url):
            raise CitationValidationError(
                "Câu trả lời RAG tham chiếu nguồn thiếu định danh."
            )
    unsupported = unsupported_concrete_values(answer, evidence)
    if unsupported:
        raise ConcreteValueValidationError(
            "Câu trả lời RAG chứa giá trị cụ thể không có trong bằng chứng."
        )


def unsupported_concrete_values(
    answer: str, evidence: tuple[EvidenceItem, ...]
) -> tuple[str, ...]:
    answer_without_citations = CITATION_PATTERN.sub("", answer)
    supported_text = " ".join(item.content for item in evidence)
    supported_values = _extract_values(supported_text)
    answer_values = _extract_values(answer_without_citations)
    return tuple(
        sorted(
            value
            for value in answer_values
            if value not in supported_values
            and not (
                "/" in value
                and all(part in supported_values for part in value.split("/"))
            )
        )
    )


def _extract_values(text: str) -> set[str]:
    return {
        _normalize_value(value)
        for value in (
            COURSE_CODE_PATTERN.findall(text)
            + CONCRETE_VALUE_PATTERN.findall(text)
        )
    }


def _normalize_value(value: str) -> str:
    compact = re.sub(r"\s+", "", value).replace(",", ".").upper()
    suffix = "%" if compact.endswith("%") else ""
    numeric = compact.removesuffix("%")
    if "/" in numeric:
        return "/".join(_canonical_decimal(part) for part in numeric.split("/")) + suffix
    try:
        return _canonical_decimal(numeric) + suffix
    except InvalidOperation:
        return compact


def _canonical_decimal(value: str) -> str:
    return format(Decimal(value).normalize(), "f")
