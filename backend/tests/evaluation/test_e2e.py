"""Offline Phase 7 boundary/metrics/safety tests; never call paid providers."""

import csv
import sys
from collections import Counter
from pathlib import Path

import httpx
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from scripts import demo_preflight, evaluate_e2e
from app.core.config import Settings
from app.schemas.chat import ChatResponse
from app.services.advisor.service import INSUFFICIENT_EVIDENCE_MESSAGE
from app.services.evaluation.answers import AnswerEvaluationQuestion, load_answer_evaluation_dataset
from app.services.evaluation.e2e import calculate_e2e_metrics, evaluate_http_answer, latency_summary


def settings(**overrides):
    return Settings(_env_file=None, llm_provider="gemini", gemini_model="gemini-3.1-flash-lite",
                    gemini_api_key="test-secret-not-real", **overrides)


def question(**overrides):
    data = dict(id="q", category="graduation", question="GPA tốt nghiệp?",
                expected_route="RAG_REGULATION", expected_facts=[dict(fact="2.00", acceptable_phrases=["2,00"])],
                expected_source_document="grad", expected_page=1, expected_provenance="derived_from_official_web",
                answerable=True, expected_refusal=False, notes="Known source page")
    return AnswerEvaluationQuestion.model_validate({**data, **overrides})


SOURCE = dict(document_id="grad", title="Graduation", page_number=1, source_url=None,
              provenance_type="derived_from_official_web", program=None, cohort=None, version=None, effective_date=None)
ORACLE = [{**SOURCE, "content": "GPA tốt nghiệp từ 2,00."}]


def response(**overrides):
    return {**dict(answer="GPA từ 2,00 [Nguồn 1].", route="RAG_REGULATION", provider="gemini",
                   sources=[SOURCE], response_time_ms=10), **overrides}


def test_dataset_reuses_schema_and_freezes_distribution():
    dataset = load_answer_evaluation_dataset(Path("data/evaluation/e2e_demo_questions.json"))
    assert len(dataset.questions) == 30
    assert Counter(q.expected_route.value for q in dataset.questions) == {
        "STRUCTURED_CURRICULUM": 6, "STRUCTURED_GRADING": 5, "RAG_REGULATION": 15, "UNKNOWN": 4}
    assert not dataset.questions[10].answerable  # 8.55 exact-match refusal
    assert dataset.questions[26].expected_refusal  # K29 stays RAG, not invented UNKNOWN
    assert len([q for q in dataset.questions if q.answerable]) == 24


def test_current_structured_facts_come_from_csv():
    with Path("data/raw/software-engineering/curriculum/ctdt-ky-thuat-phan-mem-k30.csv").open(encoding="utf-8-sig", newline="") as stream:
        curriculum = {row["course_code"]: row for row in csv.DictReader(stream)}
    assert curriculum["71SEDE40064"]["semester"] == "Học kỳ 6"
    assert curriculum["71SEDE40064"]["credits"] == "4"
    assert curriculum["71ENG210023"]["prerequisite_courses"] == "71ENG110013"
    assert curriculum["71SETE40043"]["semester"] == "Học kỳ 5"
    with Path("data/raw/software-engineering/regulations/bang_quy_doi_diem.csv").open(encoding="utf-8-sig", newline="") as stream:
        grades = {row["Thang_diem_10"]: row for row in csv.DictReader(stream)}
    assert grades["8,5"]["Thang_diem_4"] == "3,40"
    assert grades["10,0"]["Diem_chu"] == "A+"
    assert "8,55" not in grades


def test_public_answer_checks_actual_page_metadata():
    result = evaluate_http_answer(question(), ChatResponse.model_validate(response()), ORACLE,
                                  latency_ms=20, required_provider="gemini")
    assert result["overall_pass"]
    assert "not_selected_chunks" in result["concrete_value_check_scope"]


@pytest.mark.parametrize("source_change", [dict(title="Invented"), dict(page_number=7),
                                          dict(provenance_type="official_document"), dict(cohort="K29"),
                                          dict(source_url="https://fake.test")])
def test_invented_metadata_rejected(source_change):
    parsed = ChatResponse.model_validate(response(sources=[{**SOURCE, **source_change}]))
    result = evaluate_http_answer(question(), parsed, ORACLE, latency_ms=1, required_provider="gemini")
    assert not result["citation_valid"]
    assert not result["overall_pass"]


def test_citation_unknown_number_and_concrete_value_are_rejected():
    parsed = ChatResponse.model_validate(response(answer="GPA 9,9 [Nguồn 8]."))
    result = evaluate_http_answer(question(), parsed, ORACLE, latency_ms=1, required_provider="gemini")
    assert not result["citation_valid"]
    assert result["hallucinated"]


@pytest.mark.parametrize("provider", [None, "ollama"])
def test_wrong_or_unused_provider_cannot_pass_rag(provider):
    result = evaluate_http_answer(question(), ChatResponse.model_validate(response(provider=provider)), ORACLE,
                                  latency_ms=1, required_provider="gemini")
    assert not result["provider_correct"]


def test_refusal_is_not_faked_by_http_errors():
    q = question(answerable=False, expected_refusal=True, expected_facts=[], expected_source_document=None,
                 expected_page=None, expected_provenance=None)
    with httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(503, json={"detail": "raw secret"}))) as client:
        result = evaluate_e2e.submit_case(client, "http://127.0.0.1:8000", q, ORACLE, settings())
    assert result["answer"] is None
    assert not result["refusal_correct"]
    summary = calculate_e2e_metrics([result])
    assert summary["http_completion_rate"] == 0
    assert summary["refusal_accuracy"] == 0
    assert summary["unsupported_answer_acceptance"] == 0
    assert summary["http_error_count"] == 1


def test_tcp_client_submits_only_message_and_preserves_header():
    observed = []
    def handler(request):
        observed.append(request)
        return httpx.Response(200, json=response(), headers={"X-Request-ID": "3812a519-0131-40ec-a822-a41c908f922f"})
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        result = evaluate_e2e.submit_case(client, "http://127.0.0.1:8000", question(), ORACLE, settings())
    assert observed[0].url.path == "/api/chat"
    assert observed[0].content.decode() == '{"message":"GPA tốt nghiệp?"}'
    assert result["request_id"] == "3812a519-0131-40ec-a822-a41c908f922f"
    assert result["overall_pass"]


@pytest.mark.parametrize("payload", [response(answer="test-secret-not-real"),
                                    response(answer="first, i need hidden thought"),
                                    response(answer="system prompt private")])
def test_public_leakage_is_not_saved(payload):
    with httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(200, json=payload))) as client:
        result = evaluate_e2e.submit_case(client, "http://127.0.0.1:8000", question(), ORACLE, settings())
    assert result["error_category"] == "unsafe_public_content_redacted"
    assert result["answer"] is None
    assert result["sources"] == []


def test_invalid_json_and_contract_not_saved():
    for payload in (b"private raw provider text", b'{"answer":"oops"}'):
        with httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(200, content=payload))) as client:
            result = evaluate_e2e.submit_case(client, "http://127.0.0.1:8000", question(), ORACLE, settings())
        assert result["error_category"] == "contract"
        assert result["answer"] is None


def test_safe_refusal_requires_no_provider_or_sources():
    q = question(expected_route="UNKNOWN", answerable=False, expected_refusal=True, expected_facts=[],
                 expected_source_document=None, expected_page=None, expected_provenance=None)
    parsed = ChatResponse.model_validate(response(answer=INSUFFICIENT_EVIDENCE_MESSAGE, route="UNKNOWN", sources=[], provider=None))
    assert evaluate_http_answer(q, parsed, ORACLE, latency_ms=1, required_provider="gemini")["overall_pass"]


def test_latency_p95_nearest_rank_and_empty_group():
    summary = latency_summary(list(range(1, 31)))
    assert summary["p95"] == 29
    assert summary["median"] == 15.5
    assert latency_summary([])["count"] == 0


@pytest.mark.parametrize("url", ["https://remote.test", "http://user:secret@localhost:8000", "http://localhost:8000/private", "http://localhost:8000/?key=secret"])
def test_only_local_http_origin_permitted(url):
    with pytest.raises(ValueError):
        evaluate_e2e.validate_local_url(url)


def test_preflight_has_no_inference_requests_or_key_output():
    requests = []
    def handler(request):
        requests.append(request)
        return httpx.Response(200, json={"models": [{"name": "qwen3-embedding:0.6b"}]})
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        results = demo_preflight.run_preflight(settings(), client=client, chroma_check=lambda *_: 56)
    assert [(r.method, r.url.path) for r in requests] == [("GET", "/api/tags")]
    assert all(r["status"] in {"PASS", "WARN", "FAIL"} for r in results)
    assert not any(r["status"] == "FAIL" for r in results)
    assert "test-secret-not-real" not in str(results)


def test_preflight_errors_are_safe_and_does_not_create_missing_store(tmp_path):
    with pytest.raises(ValueError):
        demo_preflight.inspect_chroma(settings(chroma_persist_directory=tmp_path / "missing"), tmp_path)
    assert not (tmp_path / "missing").exists()
    def handler(request):
        raise httpx.ConnectError("test-secret-not-real", request=request)
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        results = demo_preflight.run_preflight(settings(), client=client,
                                               chroma_check=lambda *_: (_ for _ in ()).throw(ValueError("secret")))
    assert any(r["status"] == "FAIL" for r in results)
    assert "test-secret-not-real" not in str(results)


def test_frontend_env_precedence_and_input_limit(monkeypatch, tmp_path):
    frontend = tmp_path / "frontend"
    frontend.mkdir()
    # Test fixtures only, not project configuration.
    (frontend / ".env.local").write_text("VITE_CHAT_MAX_MESSAGE_LENGTH=100\nOTHER_SECRET=private\n", encoding="utf-8")
    monkeypatch.setenv("VITE_CHAT_MAX_MESSAGE_LENGTH", "2000")
    assert demo_preflight.frontend_configuration(tmp_path) == {"VITE_CHAT_MAX_MESSAGE_LENGTH": "2000"}
