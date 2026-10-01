from collections.abc import Iterable
from typing import Any

from app.services.advisor.models import EvidenceItem, EvidenceType, SourceCitation
from app.services.structured.models import StructuredSourceMetadata
from app.services.vector_store.models import VectorSearchResult


def from_structured_result(
    *,
    data: dict[str, Any],
    sources: tuple[StructuredSourceMetadata, ...],
    evidence_type: EvidenceType,
) -> tuple[EvidenceItem, ...]:
    content = _format_structured_fields(data)
    if not sources:
        return (
            EvidenceItem(
                content=content,
                evidence_type=evidence_type,
                structured_fields=data,
            ),
        )
    return tuple(
        EvidenceItem(
            content=content,
            evidence_type=evidence_type,
            document_id=source.document_id,
            title=source.title,
            source_url=source.source_url,
            provenance_type=source.provenance_type,
            program=source.program,
            cohort=source.cohort,
            version=source.version,
            structured_fields=data,
        )
        for source in sources
    )


def from_vector_results(
    results: Iterable[VectorSearchResult],
) -> tuple[EvidenceItem, ...]:
    evidence: list[EvidenceItem] = []
    for result in results:
        metadata = result.metadata
        evidence.append(
            EvidenceItem(
                content=result.text,
                evidence_type=EvidenceType.RAG_CHUNK,
                document_id=_optional_text(metadata.get("document_id")),
                title=_optional_text(
                    metadata.get("title") or metadata.get("document_name")
                ),
                page_number=_optional_int(metadata.get("page_number")),
                source_url=_optional_text(metadata.get("source_url")),
                provenance_type=_optional_text(metadata.get("provenance_type")),
                program=_optional_text(metadata.get("program")),
                cohort=_optional_text(metadata.get("cohort")),
                version=_optional_text(metadata.get("version")),
                effective_date=_optional_text(metadata.get("effective_date")),
                relevance_score=result.relevance_score,
            )
        )
    return tuple(evidence)


def citations_from_evidence(
    evidence: Iterable[EvidenceItem],
) -> tuple[SourceCitation, ...]:
    citations: list[SourceCitation] = []
    seen: set[tuple[object, ...]] = set()
    for item in evidence:
        citation = SourceCitation(
            document_id=item.document_id,
            title=item.title,
            page_number=item.page_number,
            source_url=item.source_url,
            provenance_type=item.provenance_type,
            program=item.program,
            cohort=item.cohort,
            version=item.version,
            effective_date=item.effective_date,
        )
        identity = _source_identity(item)
        if identity not in seen:
            seen.add(identity)
            citations.append(citation)
    return tuple(citations)


def format_evidence_context(evidence: Iterable[EvidenceItem]) -> str:
    blocks: list[str] = []
    source_numbers: dict[tuple[object, ...], int] = {}
    for item in evidence:
        identity = _source_identity(item)
        source_number = source_numbers.setdefault(identity, len(source_numbers) + 1)
        metadata = [
            f"loại={item.evidence_type.value}",
            f"document_id={item.document_id or 'không có'}",
            f"tiêu đề={item.title or 'không có'}",
            f"trang={item.page_number if item.page_number is not None else 'không có'}",
            f"provenance={item.provenance_type or 'không xác định'}",
            f"phiên bản={item.version or 'không có'}",
            f"ngày hiệu lực={item.effective_date or 'không có'}",
        ]
        blocks.append(
            f"[Nguồn {source_number}]\nMetadata: {'; '.join(metadata)}\nNội dung:\n{item.content}"
        )
    return "\n\n".join(blocks)


def _format_structured_fields(data: dict[str, Any]) -> str:
    return "\n".join(f"{key}: {value}" for key, value in data.items())


def _optional_text(value: object) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _optional_int(value: object) -> int | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _source_identity(item: EvidenceItem) -> tuple[object, ...]:
    return (
        item.document_id,
        item.title,
        item.page_number,
        item.source_url,
        item.version,
    )
