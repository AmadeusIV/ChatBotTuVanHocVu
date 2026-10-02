"""Offline checks for the controlled benchmark, not live API tests."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from scripts import evaluate_gemini as benchmark
from app.core.config import Settings
from app.services.advisor.errors import AdvisorModelUnavailableError


def passing_summary():
    return {
        "generation_success_rate": 1.0, "citation_validity": 1.0,
        "hallucination_count": 0, "reasoning_leakage_count": 0,
        "system_prompt_leakage_count": 0, "raw_context_leakage_count": 0,
        "rag_required_fact_accuracy": 0.75, "latency_ms": {"average": 5000},
    }


@pytest.mark.parametrize("metric,value", [
    ("generation_success_rate", 0.9), ("citation_validity", 0.99),
    ("hallucination_count", 1), ("reasoning_leakage_count", 1),
    ("system_prompt_leakage_count", 1), ("raw_context_leakage_count", 1),
    ("rag_required_fact_accuracy", 0.74),
])
def test_gate_rejects_quality_or_safety_regression(metric, value):
    summary = passing_summary()
    assert benchmark.passes_focused_gate(summary)
    summary[metric] = value
    assert not benchmark.passes_focused_gate(summary)


def test_focused_questions_and_evidence_are_unchanged():
    cases = benchmark.prepare_cases()
    selected = benchmark._load(benchmark.FOCUSED_PATH)["questions"]
    saved = {r["id"]: r for r in benchmark._load(benchmark.EVIDENCE_PATH)["questions"]}
    assert [q.id for q, _ in cases] == [q["id"] for q in selected]
    assert len(cases) == 12
    for question, evidence in cases:
        assert [item.model_dump(mode="json") for item in evidence] == saved[question.id]["evidence"]


def test_provider_error_stops_benchmark_without_quality_summary(monkeypatch, tmp_path):
    class Unavailable:
        last_diagnostics = None
        calls = 0

        def inspect_generation(self, **kwargs):
            self.calls += 1
            raise AdvisorModelUnavailableError("Model unavailable")

    generator = Unavailable()
    monkeypatch.setattr(benchmark.LangChainGeminiAnswerGenerator, "from_settings", lambda _: generator)
    monkeypatch.setattr(benchmark, "write_weak_review", lambda _: None)
    result = benchmark.run_focused(Settings(_env_file=None), tmp_path / "result.json")
    assert generator.calls == 1
    assert result["status"] == "provider_error_stopped"
    assert result["summary"] is None
    assert not result["selected"]
