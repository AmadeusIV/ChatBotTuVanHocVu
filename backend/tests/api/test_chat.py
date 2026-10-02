import asyncio
import json
import threading
from uuid import UUID

import pytest
from httpx import ASGITransport, AsyncClient

from app.api.dependencies import get_chat_service
from app.core.config import Settings
from app.main import create_app
from app.schemas.chat import ChatResponse
from app.services.advisor.errors import (
    AdvisorAuthenticationError, AdvisorError, AdvisorProviderUnavailableError,
    AdvisorRateLimitError, AdvisorRetrievalUnavailableError, AdvisorTimeoutError,
    CitationValidationError,
)
from app.services.advisor.models import SourceCitation
from app.services.advisor.service import INSUFFICIENT_EVIDENCE_MESSAGE
from app.services.chat import LazyAnswerGenerator, LazyRetrievalService
from app.services.routing.models import QueryRoute


class FakeService:
    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error
        self.messages = []
        self.threads = []

    def answer(self, message):
        self.messages.append(message)
        self.threads.append(threading.get_ident())
        if self.error:
            raise self.error
        return self.response


def app_with(service, **settings):
    application = create_app(Settings(_env_file=None, app_env="test", **settings))
    application.dependency_overrides[get_chat_service] = lambda: service
    return application


@pytest.mark.asyncio
@pytest.mark.parametrize("route", list(QueryRoute))
async def test_success_safe_schema_vietnamese_sources_and_worker_thread(route, caplog):
    source = SourceCitation(document_id="regulation", title="Quy chế đào tạo", page_number=7,
                            source_url="https://example.org/regulation", provenance_type="official_document")
    rag = route == QueryRoute.RAG_REGULATION
    service = FakeService(ChatResponse(answer="Điểm tích lũy từ 2,00 [Nguồn 1].", route=route,
                                      sources=(source,), provider="gemini" if rag else None, response_time_ms=2))
    caplog.set_level("INFO", logger="app.api")
    async with AsyncClient(transport=ASGITransport(app=app_with(service)), base_url="http://test") as client:
        response = await client.post("/api/chat", json={"message": "  Câu hỏi tiếng Việt nhạy cảm  "})
    assert response.status_code == 200
    assert service.messages == ["Câu hỏi tiếng Việt nhạy cảm"]
    assert service.threads[0] != threading.get_ident()
    assert response.json()["sources"][0] == source.model_dump(mode="json")
    assert set(response.json()) == {"answer", "route", "sources", "provider", "response_time_ms"}
    UUID(response.headers["X-Request-ID"])
    assert "Câu hỏi tiếng Việt nhạy cảm" not in caplog.text
    for hidden in ["prompt", "evidence_context", "debug", "traceback", "GEMINI_API_KEY"]:
        assert hidden not in response.text


@pytest.mark.asyncio
@pytest.mark.parametrize("payload", [{}, {"message": ""}, {"message": " \t\n"},
    {"message": "a" * 11}, {"message": 42}, {"message": None}, {"message": "\ud800"},
    {"message": "Q", "history": []}, {"message": "Q", "debug": True}])
async def test_invalid_request_never_calls_service(payload):
    service = FakeService()
    async with AsyncClient(transport=ASGITransport(app=app_with(service, chat_max_message_length=10)), base_url="http://test") as client:
        response = await client.post("/api/chat", content=json.dumps(payload).encode("utf-8"), headers={"Content-Type": "application/json"})
    assert response.status_code == 422
    assert service.messages == []
    assert set(response.json()) == {"detail"}
    assert "X-Request-ID" in response.headers


@pytest.mark.asyncio
@pytest.mark.parametrize("body", [b"{bad json", b'{"message":"\xff"}'])
async def test_invalid_json_or_utf8_is_client_error(body):
    async with AsyncClient(transport=ASGITransport(app=app_with(FakeService())), base_url="http://test") as client:
        response = await client.post("/api/chat", content=body, headers={"Content-Type": "application/json"})
    assert 400 <= response.status_code < 500


@pytest.mark.asyncio
@pytest.mark.parametrize("error,status", [
    (AdvisorProviderUnavailableError("API key secret raw Gemini JSON"), 503),
    (AdvisorAuthenticationError("secret"), 503),
    (AdvisorTimeoutError("secret"), 504), (AdvisorRateLimitError("secret"), 429),
    (AdvisorRetrievalUnavailableError("secret"), 503),
    (CitationValidationError("secret"), 502),
    (AdvisorError("secret"), 500), (RuntimeError("secret"), 500),
])
async def test_controlled_errors_never_expose_internals(error, status, caplog):
    caplog.set_level("INFO", logger="app.api")
    async with AsyncClient(transport=ASGITransport(app=app_with(FakeService(error=error))), base_url="http://test") as client:
        response = await client.post("/api/chat", json={"message": "Q"})
    assert response.status_code == status
    assert "secret" not in response.text + caplog.text
    assert type(error).__name__ not in response.text
    assert "Traceback" not in response.text
    assert "X-Request-ID" in response.headers


@pytest.mark.asyncio
async def test_structured_queries_and_unsupported_are_local_without_provider(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("Structured branch must not use providers or retrieval")
    monkeypatch.setattr(LazyAnswerGenerator, "generate", forbidden)
    monkeypatch.setattr(LazyRetrievalService, "search", forbidden)
    application = create_app(Settings(_env_file=None, llm_provider="gemini", gemini_api_key=None))
    async with AsyncClient(transport=ASGITransport(app=application), base_url="http://test") as client:
        for question, route in [
            ("Nhập môn lập trình có bao nhiêu tín chỉ?", "STRUCTURED_CURRICULUM"),
            ("Điểm 8,5 quy đổi sang điểm chữ và thang 4 như thế nào?", "STRUCTURED_GRADING"),
            ("Hôm nay thời tiết thế nào?", "UNKNOWN"),
        ]:
            response = await client.post("/api/chat", json={"message": question})
            assert response.status_code == 200
            assert response.json()["route"] == route
            assert response.json()["provider"] is None
            if route == "UNKNOWN":
                assert response.json()["answer"] == INSUFFICIENT_EVIDENCE_MESSAGE


@pytest.mark.asyncio
async def test_slow_chat_does_not_block_health():
    started, release = threading.Event(), threading.Event()
    class BlockingService:
        def answer(self, message):
            started.set()
            release.wait(5)
            return ChatResponse(answer="Không hỗ trợ.", route=QueryRoute.UNKNOWN, response_time_ms=1)
    async with AsyncClient(transport=ASGITransport(app=app_with(BlockingService())), base_url="http://test") as client:
        task = asyncio.create_task(client.post("/api/chat", json={"message": "Q"}))
        try:
            assert await asyncio.to_thread(started.wait, 2)
            response = await asyncio.wait_for(client.get("/health"), 1)
            assert response.status_code == 200
        finally:
            release.set()
            await task


@pytest.mark.asyncio
async def test_cors_and_openapi_are_usable():
    application = app_with(FakeService())
    async with AsyncClient(transport=ASGITransport(app=application), base_url="http://test") as client:
        good = await client.options("/api/chat", headers={"Origin": "http://localhost:5173",
                                                        "Access-Control-Request-Method": "POST"})
        bad = await client.options("/api/chat", headers={"Origin": "https://untrusted.example",
                                                       "Access-Control-Request-Method": "POST"})
        schema = (await client.get("/openapi.json")).json()
    assert good.headers["access-control-allow-origin"] == "http://localhost:5173"
    assert "access-control-allow-credentials" not in good.headers
    assert "access-control-allow-origin" not in bad.headers
    endpoint = schema["paths"]["/api/chat"]["post"]
    assert "requestBody" in endpoint
    assert "200" in endpoint["responses"]
    assert "message" in schema["components"]["schemas"]["ChatRequest"]["required"]


@pytest.mark.asyncio
async def test_actual_advisor_rag_validates_and_projects_sources_without_debug():
    from app.services.vector_store.models import VectorSearchResult
    from app.services.document.manifest import load_dataset_manifest
    from app.services.structured.factory import build_structured_query_service
    from app.services.advisor.service import AcademicAdvisorService
    from app.services.advisor.scope import AcademicScopePolicy
    settings = Settings(_env_file=None, llm_provider="gemini")
    application = create_app(settings)
    runtime = application.state.chat_service
    class Generator:
        calls = 0
        content = "Sinh viên cần điểm trung bình tích lũy từ 2,00 [Nguồn 1]."
        def generate(self, **kwargs):
            self.calls += 1
            assert "[Nguồn 1]" in kwargs["evidence_context"]
            return self.content
    class Retrieval:
        def search(self, query):
            return (VectorSearchResult(chunk_id="test", text="Sinh viên có điểm trung bình tích lũy toàn khóa từ 2,00 trở lên.",
                distance=0.1, relevance_score=0.9, metadata={"document_id": "regulation", "title": "Quy chế đào tạo",
                "page_number": 7, "provenance_type": "official_document"}),)
    fake = Generator()
    runtime.generator.delegate = fake
    runtime.advisor = AcademicAdvisorService(
        structured_query_service=build_structured_query_service(load_dataset_manifest(settings.dataset_manifest_path)),
        retrieval_service=Retrieval(), answer_generator=runtime.generator,
        scope_policy=AcademicScopePolicy(supported_cohort="K30"),
    )
    async with AsyncClient(transport=ASGITransport(app=application), base_url="http://test") as client:
        for _ in range(2):
            response = await client.post("/api/chat", json={"message": "GPA tích lũy để tốt nghiệp là bao nhiêu?"})
            assert response.status_code == 200
            assert response.json()["provider"] == "gemini"
            assert response.json()["sources"][0]["document_id"] == "regulation"
            assert response.json()["sources"][0]["page_number"] == 7
            assert "debug" not in response.json()
        fake.content = "Metadata: document_id=private_prompt [Nguồn 1]."
        rejected = await client.post("/api/chat", json={"message": "GPA tích lũy để tốt nghiệp là bao nhiêu?"})
        assert rejected.status_code == 200
        assert rejected.json()["answer"] == INSUFFICIENT_EVIDENCE_MESSAGE
        assert rejected.json()["sources"] == []
        assert "private_prompt" not in rejected.text
    assert fake.calls == 3  # independent requests, no memory or answer cache


@pytest.mark.asyncio
async def test_missing_local_index_maps_to_safe_503_without_provider(tmp_path, monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("Missing index must not trigger LLM")
    monkeypatch.setattr(LazyAnswerGenerator, "generate", forbidden)
    application = create_app(Settings(_env_file=None, chroma_persist_directory=tmp_path / "missing"))
    async with AsyncClient(transport=ASGITransport(app=application), base_url="http://test") as client:
        response = await client.post("/api/chat", json={"message": "GPA tích lũy để tốt nghiệp là bao nhiêu?"})
    assert response.status_code == 503
    assert "missing" not in response.text
