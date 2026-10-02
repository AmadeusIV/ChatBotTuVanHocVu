"""Application boundary: lazy local dependencies, one stateless request at a time."""

import time
from threading import Lock

from app.core.config import Settings
from app.schemas.chat import ChatResponse
from app.services.advisor.errors import AdvisorError, AdvisorRetrievalUnavailableError
from app.services.advisor.generation import AnswerGenerator
from app.services.advisor.providers import build_answer_generator
from app.services.advisor.scope import AcademicScopePolicy
from app.services.advisor.service import AcademicAdvisorService
from app.services.document.manifest import load_dataset_manifest
from app.services.embedding.ollama import OllamaEmbeddingService
from app.services.retrieval.service import SimilaritySearchService
from app.services.structured.factory import build_structured_query_service
from app.services.vector_store.chroma_store import ChromaVectorStore
from app.services.vector_store.models import VectorSearchResult


class LazyAnswerGenerator:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.delegate: AnswerGenerator | None = None
        self.called = False

    def generate(self, *, question: str, evidence_context: str) -> str:
        self.called = True
        if self.delegate is None:
            self.delegate = build_answer_generator(self.settings)
        return self.delegate.generate(question=question, evidence_context=evidence_context)


class LazyRetrievalService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.delegate: SimilaritySearchService | None = None

    def search(self, query: str) -> tuple[VectorSearchResult, ...]:
        if self.delegate is None:
            try:
                if not self.settings.chroma_persist_directory.is_dir():
                    raise ValueError("Local vector index is absent")
                store = ChromaVectorStore.from_settings(self.settings)
                if store.count() == 0:
                    raise ValueError("Local vector index is empty")
                self.delegate = SimilaritySearchService(
                    embedding_service=OllamaEmbeddingService.from_settings(self.settings),
                    vector_store=store, default_top_k=self.settings.retrieval_top_k,
                )
            except Exception:
                raise AdvisorRetrievalUnavailableError("Dữ liệu tra cứu chưa sẵn sàng.") from None
        return self.delegate.search(query)


class ChatApplicationService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.generator = LazyAnswerGenerator(settings)
        self.advisor: AcademicAdvisorService | None = None
        self._lock = Lock()

    def answer(self, message: str) -> ChatResponse:
        started = time.perf_counter()
        # Target demo is single-user. Serialize shared sync clients/diagnostics;
        # this lock is held in a worker, never in the event loop.
        with self._lock:
            self.generator.called = False
            try:
                if self.advisor is None:
                    structured = build_structured_query_service(load_dataset_manifest(self.settings.dataset_manifest_path))
                    self.advisor = AcademicAdvisorService(
                        structured_query_service=structured,
                        retrieval_service=LazyRetrievalService(self.settings),
                        answer_generator=self.generator,
                        scope_policy=AcademicScopePolicy(supported_cohort=self.settings.cohort_name),
                    )
                result = self.advisor.answer(message, include_debug=False)
            except AdvisorError:
                raise
            except Exception:
                raise AdvisorError("Xử lý yêu cầu thất bại.") from None
            return ChatResponse(
                answer=result.answer, route=result.route, sources=result.sources,
                provider=self.settings.llm_provider if self.generator.called else None,
                response_time_ms=round((time.perf_counter() - started) * 1000, 3),
            )
