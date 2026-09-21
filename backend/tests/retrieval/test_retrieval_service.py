from pathlib import Path

import pytest

from app.services.document.models import DocumentChunk, DocumentMetadata
from app.services.embedding.errors import EmptyEmbeddingInputError
from app.services.retrieval.service import SimilaritySearchService
from app.services.vector_store.chroma_store import ChromaVectorStore


class QueryEmbeddingService:
    model_name = "fake-query-embedding"

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [[1.0, 0.0] for _ in texts]

    def embed_query(self, text: str) -> list[float]:
        return [1.0, 0.0]


def _chunk(chunk_id: str, text: str) -> DocumentChunk:
    return DocumentChunk(
        chunk_id=chunk_id,
        chunk_index=int(chunk_id.rsplit("-", 1)[-1]),
        text=text,
        metadata=DocumentMetadata(
            document_id="document-1",
            document_name="quy-che.pdf",
            file_type="pdf",
            title="Quy chế đào tạo",
            page_number=1,
            provenance_type="official_document",
        ),
    )


def _service(tmp_path: Path) -> SimilaritySearchService:
    store = ChromaVectorStore(
        persist_directory=tmp_path / "chroma",
        collection_name="retrieval_test",
    )
    store.replace_document(
        [
            _chunk("chunk-0", "Điều kiện tốt nghiệp"),
            _chunk("chunk-1", "Quy định đăng ký học phần"),
            _chunk("chunk-2", "Quy định điểm GPA"),
        ],
        [[1.0, 0.0], [0.8, 0.2], [0.0, 1.0]],
    )
    return SimilaritySearchService(
        embedding_service=QueryEmbeddingService(),
        vector_store=store,
        default_top_k=2,
    )


def test_retrieval_uses_default_and_explicit_top_k(tmp_path: Path) -> None:
    service = _service(tmp_path)

    default_results = service.search("điều kiện tốt nghiệp")
    one_result = service.search("điều kiện tốt nghiệp", top_k=1)

    assert len(default_results) == 2
    assert len(one_result) == 1
    assert one_result[0].chunk_id == "chunk-0"


def test_retrieval_result_contains_text_score_and_source_metadata(
    tmp_path: Path,
) -> None:
    result = _service(tmp_path).search("điều kiện tốt nghiệp", top_k=1)[0]

    assert result.text == "Điều kiện tốt nghiệp"
    assert result.distance == pytest.approx(0.0)
    assert result.relevance_score == pytest.approx(1.0)
    assert result.metadata["document_name"] == "quy-che.pdf"
    assert result.metadata["page_number"] == 1
    assert result.metadata["provenance_type"] == "official_document"


def test_empty_query_is_rejected(tmp_path: Path) -> None:
    service = _service(tmp_path)

    with pytest.raises(EmptyEmbeddingInputError):
        service.search("   ")
