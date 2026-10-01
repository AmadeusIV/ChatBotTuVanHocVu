import pytest

from app.services.advisor.errors import MalformedAdvisorResponseError
from app.services.advisor.models import EvidenceItem, EvidenceType
from app.services.advisor.validation import (
    unsupported_concrete_values,
    validate_rag_answer,
)


def _evidence() -> tuple[EvidenceItem, ...]:
    return (
        EvidenceItem(
            content="Sinh viên phải đạt GPA từ 2,00 và tích lũy đủ 120 tín chỉ.",
            evidence_type=EvidenceType.RAG_CHUNK,
            document_id="regulation-1",
            title="Quy chế đào tạo",
            page_number=7,
        ),
    )


def test_valid_rag_answer_uses_existing_marker_and_supported_values() -> None:
    validate_rag_answer(
        "Sinh viên cần GPA từ 2,00 và đủ 120 tín chỉ [Nguồn 1].",
        _evidence(),
    )


@pytest.mark.parametrize(
    "answer",
    [
        "Sinh viên cần GPA từ 2,00.",
        "Sinh viên cần GPA từ 2,00 [Nguồn 2].",
        "Okay, let's inspect Metadata: document_id=x [Nguồn 1].",
        "Sinh viên cần GPA 6,9 [Nguồn 1].",
    ],
)
def test_invalid_rag_answers_are_rejected(answer: str) -> None:
    with pytest.raises(MalformedAdvisorResponseError):
        validate_rag_answer(answer, _evidence())


def test_source_number_is_ignored_by_concrete_value_guard() -> None:
    assert unsupported_concrete_values("Đủ điều kiện [Nguồn 1].", _evidence()) == ()


def test_fraction_is_supported_when_both_components_are_in_evidence() -> None:
    evidence = (
        EvidenceItem(
            content="Điểm 8,5 theo thang 10 tương ứng 4 theo thang 4.",
            evidence_type=EvidenceType.RAG_CHUNK,
            document_id="grade-1",
        ),
    )

    assert unsupported_concrete_values("Mức quy đổi là 4/4 [Nguồn 1].", evidence) == ()
