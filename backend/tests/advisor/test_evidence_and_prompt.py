from app.services.advisor.evidence import (
    citations_from_evidence,
    format_evidence_context,
    from_vector_results,
)
from app.services.advisor.models import EvidenceItem, EvidenceType
from app.services.advisor.prompts import ACADEMIC_ADVISOR_PROMPT, SYSTEM_PROMPT
from app.services.vector_store.models import VectorSearchResult


def test_prompt_injects_context_and_requires_vietnamese_output() -> None:
    messages = ACADEMIC_ADVISOR_PROMPT.format_messages(
        question="Điều kiện tốt nghiệp là gì?",
        evidence_context="[Nguồn 1] GPA tối thiểu là 2,0.",
    )

    assert "Trả lời bằng tiếng Việt" in SYSTEM_PROMPT
    assert "Không tự tạo" in SYSTEM_PROMPT
    assert "[Nguồn 1] GPA tối thiểu là 2,0." in messages[1].content
    assert "Điều kiện tốt nghiệp là gì?" in messages[1].content


def test_vector_evidence_preserves_null_and_unverified_metadata() -> None:
    result = VectorSearchResult(
        chunk_id="chunk-1",
        text="Quy định thử nghiệm",
        distance=0.2,
        relevance_score=0.8,
        metadata={
            "document_id": "doc-1",
            "title": "Quy định",
            "provenance_type": "unverified",
        },
    )

    evidence = from_vector_results((result,))[0]

    assert evidence.page_number is None
    assert evidence.source_url is None
    assert evidence.provenance_type == "unverified"
    assert "trang=không có" in format_evidence_context((evidence,))


def test_citations_are_deduplicated_without_fabricating_metadata() -> None:
    item = EvidenceItem(
        content="Nội dung",
        evidence_type=EvidenceType.RAG_CHUNK,
        document_id="doc-1",
        title="Quy chế",
        page_number=7,
        provenance_type="official_document",
    )

    citations = citations_from_evidence((item, item))

    assert len(citations) == 1
    assert citations[0].page_number == 7
    assert citations[0].source_url is None
    assert format_evidence_context((item, item)).count("[Nguồn 1]") == 2
    assert "[Nguồn 2]" not in format_evidence_context((item, item))
