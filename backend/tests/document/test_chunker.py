from app.services.document.chunker import chunk_document
from app.services.document.cleaner import clean_text
from app.services.document.models import (
    DocumentMetadata,
    DocumentSection,
    LoadedDocument,
)


def _document(text: str) -> LoadedDocument:
    metadata = DocumentMetadata(
        document_id="document-1",
        document_name="quy-che.txt",
        source="https://example.edu.vn/quy-che",
        file_type="txt",
        section="Quy định tín chỉ",
    )
    return LoadedDocument(
        document_id=metadata.document_id,
        document_name=metadata.document_name,
        source=metadata.source,
        file_type=metadata.file_type,
        sections=(DocumentSection(text=text, metadata=metadata),),
    )


def test_chunk_size_behavior() -> None:
    chunks = chunk_document(
        _document("0123456789ABCDEFGHIJ"),
        chunk_size=10,
        chunk_overlap=0,
    )

    assert [chunk.text for chunk in chunks] == ["0123456789", "ABCDEFGHIJ"]
    assert all(len(chunk.text) <= 10 for chunk in chunks)


def test_chunk_overlap_behavior() -> None:
    chunks = chunk_document(
        _document("0123456789ABCDEFGHIJ"),
        chunk_size=10,
        chunk_overlap=3,
    )

    assert chunks[0].text[-3:] == chunks[1].text[:3]
    assert chunks[0].text == "0123456789"
    assert chunks[1].text == "789ABCDEFG"


def test_chunk_overlap_does_not_start_in_the_middle_of_a_word() -> None:
    chunks = chunk_document(
        _document("Quy định học vụ dành cho sinh viên toàn trường."),
        chunk_size=24,
        chunk_overlap=5,
    )

    assert [chunk.text for chunk in chunks] == [
        "Quy định học vụ dành",
        "dành cho sinh viên toàn",
        "toàn trường.",
    ]


def test_chunk_metadata_is_preserved() -> None:
    source_document = _document("Quy định về số tín chỉ tối thiểu.")

    chunks = chunk_document(source_document, chunk_size=100, chunk_overlap=10)

    assert len(chunks) == 1
    assert chunks[0].metadata == source_document.sections[0].metadata
    assert chunks[0].chunk_index == 0
    assert len(chunks[0].chunk_id) == 64


def test_chunk_ids_are_deterministic() -> None:
    source_document = _document("Quy định về số tín chỉ tối thiểu.")

    first = chunk_document(source_document, chunk_size=100, chunk_overlap=10)
    second = chunk_document(source_document, chunk_size=100, chunk_overlap=10)

    assert [chunk.chunk_id for chunk in first] == [chunk.chunk_id for chunk in second]


def test_cleaning_preserves_vietnamese_unicode() -> None:
    decomposed_text = "Quy định   học vụ\r\n\r\n\r\nSinh viên"

    cleaned = clean_text(decomposed_text)

    assert cleaned == "Quy định học vụ\n\nSinh viên"
