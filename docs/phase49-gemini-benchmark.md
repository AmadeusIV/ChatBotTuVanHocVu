# Phase 4.9 — integration complete, live evaluation incomplete

## Architecture and configuration

The existing `AnswerGenerator` interface has two adapters selected by a small
factory: Ollama and Gemini (`ChatGoogleGenerativeAI`). AcademicAdvisorService,
the deterministic branches, retrieval, prompt and validators are unchanged.
Added direct dependency: `langchain-google-genai>=4.4,<5.0` (installed 4.4.0,
google-genai 2.26.0). Added settings: GEMINI_API_KEY, GEMINI_MODEL,
GEMINI_TIMEOUT_SECONDS. Ollama remains the default; no automatic failover.

The initial Gemini 2.5 Flash Lite generation call returned HTTP 404. Following
explicit user approval, Gemini 3.1 Flash Lite was evaluated in a separate file.
The model override was limited to benchmark processes; the user's .env was
not modified. No API key is included in logs, artifacts or this report.
Only question/prompt/selected context crosses the Gemini boundary; see
[architecture](architecture.md) for privacy and provider-term limitations.

## Controlled focused evaluation

Exactly the same 12 question IDs, expected labels, prompt, saved normalized
evidence, temperature 0 and 768 output-token budget are used. Historical
artifacts are not overwritten. Provider errors stop each invocation; explicit
resumes preserve measured output and do not retry rejected answers.

The 3.1 run is incomplete: 7 output-bearing cases, 6 accepted and 1 rejected
by citation validation (ans-rag-05). The eighth case stopped on HTTP 503.
Earlier invocations also encountered controlled provider-unavailable errors;
their exact HTTP codes were not captured. There was no observed 429 error.
This does not establish permanent quota, free-tier eligibility or availability.

There is no valid complete 12-case quality summary. Among the seven output
cases: accepted rate 6/7, measured fact coverage 6/7 when rejected output counts
as zero, citations valid on 6/6 accepted answers, no empty output or model
refusal observed. No leakage markers were detected. No hallucination was
detected on accepted answers by the existing automated checks, which are not a
proof of semantic correctness. Provider errors are NOT model false refusals.
With one rejected answer already, even 11/12 accepted would miss the 95% gate.
The full 44-question evaluation was therefore not executed.

| Focused metric | Qwen3 4B, 12 cases | Qwen3 8B, 12 cases | Gemini 3.1, incomplete |
|---|---:|---:|---|
| Accepted generation | 50% | 100% | 6/7 output cases; not full result |
| Required-fact accuracy | 41.67% | 75% | Full metric unavailable |
| Citation validity | 100% accepted | 100% | 6/6 accepted; one rejection |
| False refusal | 50% | 0% | None in seven output cases |
| Average latency | 64.32 s | 92.39 s | 3.80 s, output cases only |
| Median latency | 67.91 s | 87.23 s | 3.64 s, output cases only |
| Maximum latency | 77.04 s | 145.65 s | 5.44 s, output cases only |

These provisional Gemini timings exclude failed calls, manual diagnostics,
resumption delays and local retrieval. They cannot establish production
reliability or a fair completed benchmark victory.

| Stage, seven output cases | Average ms | Median ms | P95 ms | Maximum ms |
|---|---:|---:|---:|---:|
| Prompt construction | 1.968 | 0.465 | 5.988 | 6.275 |
| API round trip | 3799.052 | 3640.859 | 5318.939 | 5441.218 |
| Output validation | 0.353 | 0.381 | 0.538 | 0.587 |
| Total focused case | 3801.991 | 3642.765 | 5322.071 | 5442.502 |

P95 uses linear interpolation. Retrieval and total live RAG request timings
remain unmeasured for Gemini because the full evaluation gate was not passed.

## Five weak-case review (labels unchanged)

- ans-rag-03: Qwen wording mismatch (A), not missing English/B2 meaning.
  Gemini includes the exact expected wording and B2; both convey the core fact.
- ans-rag-05: Qwen threshold wording mismatch (A), plus semantic conflation of
  graded passing scores with ungraded P (C). Gemini output failed citation
  validation (E); no approved final answer is available for semantic comparison.
- ans-rag-11: Qwen omitted the 2/3 workload condition (B). Gemini pending.
- ans-rag-12: Qwen omitted the 3/2 workload condition (B). Gemini pending;
  this question is only in the gated full dataset.
- ans-rag-16: Qwen wording mismatch (A); its meaning matches the expected fact.
  Gemini pending.

This is review against saved evidence, not fresh official-source verification.
The concrete-value guard does not detect every semantic misunderstanding.

## Regression and decision

- Backend suite: 189 passed; no skipped tests reported.
- Routing: 36/36 (100%), unchanged.
- Retrieval: 40 questions; Hit@1 0.771429, Hit@3 0.971429, Hit@5 1.0,
  MRR 0.864286, FactRecall@5 1.0, unchanged.
- compileall and pip check passed; git diff --check passed (CRLF notices only).

Do not promote Gemini to primary yet. Keep the established local configuration;
Qwen3 8B remains a reliable but slow local candidate, not activated auto-fallback.
Next work requires resolving Gemini availability, completing the focused run
without relaxing validators, and then deciding whether another controlled
experiment is warranted. No chat endpoint or frontend was implemented.

PHASE 4.9 NOT COMPLETE
