from app.services.embedding.base import EmbeddingService
from app.services.embedding.errors import EmptyEmbeddingInputError
from app.services.vector_store.chroma_store import ChromaVectorStore
from app.services.vector_store.models import VectorSearchResult


class SimilaritySearchService:
    """Embed one query and return baseline cosine-nearest document chunks."""

    def __init__(
        self,
        *,
        embedding_service: EmbeddingService,
        vector_store: ChromaVectorStore,
        default_top_k: int,
    ) -> None:
        if default_top_k <= 0:
            raise ValueError("default_top_k must be greater than zero")
        self._embedding_service = embedding_service
        self._vector_store = vector_store
        self._default_top_k = default_top_k

    def search(
        self,
        query: str,
        *,
        top_k: int | None = None,
    ) -> tuple[VectorSearchResult, ...]:
        if not query.strip():
            raise EmptyEmbeddingInputError("Search query must not be blank")
        resolved_top_k = self._default_top_k if top_k is None else top_k
        if resolved_top_k <= 0:
            raise ValueError("top_k must be greater than zero")
        query_embedding = self._embedding_service.embed_query(query)
        return self._vector_store.search(query_embedding, top_k=resolved_top_k)
