# MVP Architecture

Status: **Accepted**

## Scope

- Institution: Van Lang University
- Faculty: Faculty of Mechanical, Electrical and Computer Engineering
- Program: Software Engineering
- Documents: 3–5 verified PDF, DOCX, or TXT academic documents
- Structured data: Software Engineering K30 curriculum CSV

The MVP is not designed for the entire university.

## Decision

Use a modular monolith with local retrieval and selectable generation:

```text
React frontend
  → FastAPI API
  → Application services
  → RAG service
  → local embeddings / Chroma / documents
  → configured generation: Ollama (local) or Gemini Developer API (external)
```

Document ingestion runs through a CLI. Chat requests are stateless. Persistent
chat history, authentication, PostgreSQL, OCR, document-management APIs, agents,
hybrid search, reranking, and distributed infrastructure are outside MVP scope.

## Ingestion data boundary

```text
Dataset manifest
  ├── PDF / DOCX / TXT → parser → cleaner → chunker → document chunks
  └── curriculum CSV  → schema validation → structured course records
```

The curriculum is kept structured and is not converted into text chunks. The
grade conversion table is also kept structured and is never embedded.
Manifest semantic/provenance metadata takes precedence over caller-provided or
file-derived semantic values. Technical extraction metadata—file name, file
type, page number, and section—continues to come from the parser. Unknown
manifest values remain null. SHA-256 verification is performed only when a
manifest entry supplies a checksum.

`scripts/validate_dataset.py` is a read-only local validation entry point. It
validates the manifest and checksums, parses documents, loads the curriculum,
and reports extraction/chunk statistics without embedding or vector indexing.

## Phase 3 vector baseline

```text
Document chunks
  → OllamaEmbeddingService (/api/embed)
  → IndexingService
  → ChromaVectorStore (persistent cosine collection)
  → SimilaritySearchService
```

The provider boundary is a small Python protocol. LangChain is intentionally
not used in this phase because direct Ollama HTTP and Chroma APIs are simpler
and independently testable. Curriculum CSV records remain outside the vector
index.

Chroma records use deterministic `chunk_id` values. Re-indexing upserts current
chunks and then removes stale IDs for the same document. The same ID updates
manifest metadata without creating duplicates. Removed documents require an
explicit delete call, and collection recreation requires explicit confirmation.
Null metadata fields are omitted because missing provenance must not be stored
as fabricated values.

## Phase 4A structured query branch

```text
Student query
  → DeterministicQueryRouter
      ├── STRUCTURED_CURRICULUM → CurriculumLookupService → curriculum CSV
      ├── STRUCTURED_GRADING   → GradeConversionLookupService → grade CSV
      ├── RAG_REGULATION       → existing PDF retrieval branch
      └── UNKNOWN              → no lookup
```

The router uses explicit course-code, known-course-name, grade-conversion,
curriculum-intent, and regulation-intent rules. It returns the selected route,
the rule reason, and a normalized query; it does not fabricate confidence.
Structured lookups return typed data and manifest-backed source metadata only.
Missing course or score records return no data instead of inferred values.

This branch remains inside the modular monolith and has no HTTP endpoint yet.
It does not invoke an LLM, embeddings, Chroma, or the PDF retriever. Natural
language answer construction is reserved for Phase 4B.

## Phase 4B grounded answer orchestration

```text
Question
  → StructuredAcademicQueryService / DeterministicQueryRouter
      ├── STRUCTURED_CURRICULUM → exact lookup → deterministic answer
      ├── STRUCTURED_GRADING   → exact lookup → deterministic answer
      ├── RAG_REGULATION       → SimilaritySearchService
      │                           → evidence sufficiency check
      │                           → LangChain prompt → ChatOllama(qwen3:4b)
      └── UNKNOWN              → safe insufficient-evidence response
  → AdvisorAnswer(answer, route, sources, evidence_count)
```

`AcademicAdvisorService` is the service-level boundary. Structured and vector
results are normalized to a small `EvidenceItem` model, and returned sources
are deduplicated without inventing absent URLs or page numbers. Debug metadata
is opt-in and separate from the user-facing answer.

Structured course and grade answers are rendered deterministically. This keeps
course codes, credits, semesters, prerequisites, prior courses, and conversion
values exact and avoids an unnecessary LLM call. Unverified grade provenance is
shown explicitly.

Only the regulation branch uses LangChain. The prompt produces messages for
the configured provider, which returns an `AIMessage`; the adapter extracts
final text and safe diagnostics. Ollama uses `reasoning=True` to separate
reasoning into a private provider field, not to disable internal thinking.
Phase 4.8 demonstrated that `think=false` on the installed 4B Thinking model
put reasoning into final content and failed validation. Empty output and
reasoning markers are rejected rather than stripped.

Before RAG generation, a conservative deterministic policy requires retrieved
evidence and direct lexical support. Time-sensitive or personal markers such as
"năm nay", "gần nhất", or "của tôi" must also be present in evidence. This is
only a baseline guard, not a proof of answerability. No global similarity
threshold is enabled; `RETRIEVAL_SCORE_THRESHOLD` remains available for future
calibration against evaluation data.

The prompt restricts answers to supplied evidence, requires Vietnamese output
and `[Nguồn N]` citations, states source trust order, handles conflicts, and
requires a safe refusal when evidence is insufficient. The existing loaders,
chunker, embedding provider, Chroma adapter, retriever, and structured lookups
remain framework-independent for simplicity and testability.

## Phase 4.5 answer-quality evaluation

The versioned answer dataset contains 44 Vietnamese questions spanning all four
routes. Human-authored expected facts are copied from structured CSV records or
the evidence labels already verified for the Phase 3.5 PDF retrieval dataset.
Unsupported, personal-data, current-schedule, out-of-cohort, and unrelated
questions explicitly expect refusal.

`scripts/evaluate_answers.py` uses recording adapters around the existing
structured service, retriever, and answer generator. These adapters observe
evidence and whether the LLM was called without changing pipeline behavior. The
runner validates Ollama models and the Chroma vector count before execution and
never downloads a model.

The baseline judge is deterministic. It measures route accuracy, exact
structured-fact preservation, RAG required-fact coverage, citation-to-evidence
mapping, expected document/page/provenance, refusal classification, response
cleanliness, and latency. A hallucination is counted when an answer introduces
a concrete number, percentage, fraction, date-like value, or course code absent
from supplied evidence. This deliberately does not claim to detect every
unsupported natural-language statement; no LLM-as-judge is used.

The first complete live baseline used 56 Chroma vectors and the configured
`qwen3:4b`/`qwen3-embedding:0.6b` models. Retrieval metrics exactly matched the
Phase 3.5 baseline, while answer-level evaluation found seven routing failures,
one out-of-cohort unsafe answer, one unsupported concrete value, three rejected
malformed reasoning responses, and reasoning-style leakage across every LLM
call. Leaked reasoning is represented by flags and redaction metadata rather
than stored verbatim in the result artifact. These findings block API exposure
until a later optimization phase; no production pipeline setting was changed
during the baseline.

## Baseline stack

- Python 3.11+
- FastAPI
- LangChain
- Ollama
- `qwen3:4b`
- `qwen3-embedding:0.6b`
- Chroma
- pytest
- React, Vite, and TypeScript

Official retrieved documents are the primary source of academic knowledge. If
the retrieved context is insufficient or conflicting, the system must say so
instead of inventing a policy.

## Local deployment

The target is a Windows laptop with 16 GB RAM and an NVIDIA RTX 3060 with 6 GB
VRAM. The demo is single-user, uses one FastAPI worker, and avoids concurrent
model workloads.

## Phase 4.9 selectable generation and external data boundary

`AnswerGenerator` remains the small provider-independent interface.
`build_answer_generator` selects `LangChainOllamaAnswerGenerator` or
`LangChainGeminiAnswerGenerator` using `LLM_PROVIDER`. The advisor service has
no Gemini-specific business logic. Ollama remains the default until measured
results justify a change. No chat API or frontend was implemented in Phase 4.9;
Phase 5 adds the chat API described below.

```text
Question → deterministic router
  ├─ curriculum / grading → local lookup → deterministic answer
  └─ regulation → local embedding → local Chroma → selected EvidenceItem objects
                  → scope / sufficiency → unchanged prompt
                  → Ollama local OR Gemini Developer API
                  → unchanged safety validators → deterministic source metadata
```

Only the question, system prompt, and selected evidence/context are sent to
Gemini for generation. Retrieval, embeddings (`qwen3-embedding:0.6b`), Chroma,
raw documents, and structured CSV data remain local. The Gemini adapter does
not upload the full corpus, database, unrelated files, evaluation artifacts,
environment variables, or credentials as model content. The API key is used
only for provider authentication. Tracing is disabled for Gemini invocations
so prompts are not copied to LangSmith by an environment-enabled tracer.

`GEMINI_API_KEY` is a secret settings field excluded from settings dumps and
representations. `.env` remains ignored; `.env.example` has only an empty key.
`GEMINI_MODEL` and `GEMINI_TIMEOUT_SECONDS` are configurable. The Developer API
backend is explicit and thought output is excluded. SDK-level attempts remain
one; Phase 4.9.1 adds an application-level bounded retry for transient errors
only (at most two additional calls, configurable backoff and delay cap).
Authentication, unavailable model, quota/rate-limit, timeout, networking,
blocked, empty, and malformed responses become controlled internal errors or
the existing safe fallback. Raw SDK errors are not returned or logged.

The initial model candidate is `gemini-2.5-flash-lite`, chosen for a latency
benchmark, not established Vietnamese academic accuracy. Model access and
free-tier eligibility are account-dependent and must be measured. Unpaid API
services may use submitted content to improve Google products; review the
[Gemini terms](https://ai.google.dev/gemini-api/terms) before sending non-public
student data. Use public academic evidence only in this experiment. Quotas,
pricing, retention, and provider terms are externally controlled and can change.

`scripts/evaluate_gemini.py` reuses exactly the Phase 4.8 focused IDs and saved
Phase 4.7 evidence, temperature 0 and 768 output tokens. It checkpoints accepted
answers and safe diagnostics, redacts rejected output, and stops immediately on
provider errors without silently substituting a model. The same semantic prompt
is used; only the provider-native message encoding differs. Gemini thought
visibility is off; internal reasoning is not claimed to be disabled.

Full evaluation is gated on >=95% success, 100% citation validity, no detected
hallucination/leakage, >=75% fact coverage, and average latency below half the
92.39-second 8B focused baseline. This is an experiment selection rule, not a
hard-coded academic-answer rule or an interactive latency SLA. Full evaluation
uses the unchanged 44 questions and a separate Phase 4.9 result file. Literal
fact matching and concrete-value checks do not establish full semantic
correctness. Five weak Qwen cases receive a separate evidence-level review;
expected labels are not edited.

Focused latency uses saved evidence, so retrieval time is not measured there.
Prompt construction, API round trip, and validation are observed separately.
Full evaluation records live retrieval and total request time; output validation
timing is a separate remeasurement after the service returns, not instrumentation
of the original validation invocation.

Possible future deployment: Gemini primary with explicit Qwen3 8B local fallback.
This is design only. No automatic failover is activated; outages and quota
limits surface as controlled provider errors. A fallback policy would require
documented triggers, user-visible provider changes, latency limits, and separate
evaluation before activation.

### Phase 4.9.1 reliability and citation clarification

`GeminiRetryRunner` surrounds only the provider invocation. Parsing, scope,
sufficiency and answer validation remain outside retry. Retryable failures are
HTTP 408/429/500/502/503/504, transport errors and timeouts. Authentication,
invalid request, unsupported model, unknown SDK errors, malformed response,
safety blocks and citation/concrete-value rejections are not retried.
An explicitly indicated daily quota limit is not treated as transient.
SDK retries remain disabled to avoid multiplying attempt budgets.

`GEMINI_MAX_RETRIES` defaults to 2 (additional attempts, maximum 2).
`GEMINI_RETRY_BASE_SECONDS` defaults to 1.0 and
`GEMINI_RETRY_MAX_DELAY_SECONDS` defaults to 10.0 (maximum 30).
Valid numeric/HTTP-date Retry-After or google.rpc.RetryInfo delays are preferred.
If the delay exceeds the configured cap, fail safely instead of retrying early
or blocking for an unbounded wait. No jitter dependency is introduced.
The configured timeout applies per attempt; total request time can include up
to three attempt timeouts plus two bounded waits. These synchronous services
must not be called directly in an async route without an execution strategy.

Safe per-attempt diagnostics record status, category, duration, retry delay and
quota/daily-limit indication booleans, never raw exception details or keys.
Provider failures and model refusals/rejections are reported separately.
Transient provider failures are not counted as model false refusals.
Only RAG generation invokes this runner; deterministic answers never do.

The unchanged-prompt Phase 4.9.1 run reproduced ans-rag-05's combined marker
`[Nguồn 1, Nguồn 2]`, which the existing validator correctly rejects. The only
prompt clarification says to use individual `[Nguồn 1] [Nguồn 2]` markers.
No citation normalization, source rewriting or validator weakening was added.
The rejected Phase 4.9 answer was redacted, so its original exact marker cannot
be retrospectively proven. New diagnostics preserve final text for ans-rag-05
only after the unchanged cleanliness guard; no reasoning is retained.

Before/after prompt hashes and separate focused artifacts preserve this
distinction. Questions, labels, evidence, model, temperature and output budget
remain fixed. Historical Qwen comparison uses equivalent semantic requirements
but does not claim byte-identical prompts after the formatting clarification.
Run `python scripts/evaluate_gemini_reliability.py --output
data/evaluation/results/phase491_gemini_citation_clarification_benchmark.json`
from the activated project virtual environment. This benchmark explicitly pins
the approved 3.1 Flash Lite candidate for reproducibility without changing .env
or application defaults. Its full evaluation is run only if the existing gate
passes and stored in phase491_gemini_answer_results.json.

## Phase 5 HTTP boundary

POST /api/chat is a thin synchronous FastAPI route. FastAPI runs it in the
Starlette worker thread pool, so blocking local retrieval/provider work does
not occupy the event loop. A per-app ChatApplicationService lazily constructs
the unchanged advisor, structured data, retrieval and generator. Static data
and clients are cached; messages/history are not. A worker-thread lock serializes
demo chat calls; GET /health remains independent and never probes an LLM.

Explicit schemas project answer/route/source metadata/actual provider/time only.
Structured and unsupported answers expose provider null and invoke no LLM.
Public errors are fixed Vietnamese messages with controlled HTTP mappings.
Request IDs and safe operational logging are implemented without logging the
question, prompt, evidence, credentials or raw provider errors. Local CORS
origins stay configurable and credentials disabled. At Phase 5 there was no
frontend. There is still no debug endpoint, authentication, persistent history,
WebSocket or automatic failover.

The Gemini privacy boundary above is unchanged. Source metadata remains
deterministic; validators and the academic pipeline are not modified in Phase 5.
Initialization/index/provider failures fail safely rather than silently creating
a new answer source or invoking another model. API details, startup, timeouts,
queue/cancellation limitations and examples are in [api.md](api.md).

## Phase 6 local frontend

React 19 and Vite provide one page, without a router or UI framework.
ChatPage owns volatile visual message state and an AbortController; components
separate input, answers, loading, examples and actual source metadata. A small
fetch client calls only FastAPI, projects the public response contract, reads
X-Request-ID and maps errors to safe Vietnamese messages. No raw diagnostics,
provider responses or credentials are rendered. Text is escaped by React;
only credential-free http(s) citation links are allowed.

The browser does not persist messages or send conversation history. Duplicate
submissions are blocked while pending. Browser cancellation stops waiting only;
synchronous server work may continue. Source provenance is explicit, including
the unverified grading warning. Public Vite environment values configure only
backend URL and message length; Gemini credentials remain backend-only.

This phase does not change routing, retrieval, generation, source validation,
datasets or provider defaults. Setup, tests and manual TCP/browser evidence
are documented in [frontend.md](frontend.md).

## Phase 7 evaluation boundary and minimal hardening

The Phase 7 runner calls only the real stateless HTTP/TCP API. It reuses the
existing answer-evaluation question schema and deterministic judgments. Its
local source-page/CSV oracle verifies public citations but is not the selected
retrieved evidence: the API does not expose raw chunks, and no debug endpoint
was added. Model identity requires backend launch attestation because the
public contract deliberately returns provider only.

Reproduced routing gaps were fixed by a few supported grading/graduation/GPA
intent rules; the integer-score branch now uses normalized Vietnamese text.
Exact-match score lookup, source metadata, prompt, sufficiency/scope policies,
concrete-value/citation validators, retrieval and indexing remain unchanged.
Three Phase 7 literal-label false negatives were reviewed separately from code
changes; original dataset bytes and before/after artifacts are preserved.

Read-only demo preflight queries Ollama tags and the existing Chroma collection,
validates local files/configuration and checks key presence without generation.
It never creates a collection or downloads/indexes models. Provider 429 events
remain explicit failures rather than refusal/failover. Review the operational
limits and partial optional browser smoke in [phase7-e2e-evaluation.md](phase7-e2e-evaluation.md)
and use [demo-script.md](demo-script.md) for the university demo.
