# Phase 5 — stateless chat HTTP API

## Contract

`POST /api/chat`, JSON body `{"message":"..."}`. The only permitted input field
is message: required strict string, trimmed, nonblank, valid Unicode scalar text,
length at most CHAT_MAX_MESSAGE_LENGTH (default 2000 characters after trimming).
Invalid JSON/UTF-8 is a client error; schema failures return 422 without echoing
input or validator internals. There is no history/session/debug parameter.

Example response (illustrative; actual answer and sources come from the service):

```json
{
  "answer": "Hiện tại tôi chưa tìm thấy đủ thông tin trong dữ liệu học vụ đã được xác minh để trả lời chính xác câu hỏi này.",
  "route": "UNKNOWN",
  "sources": [],
  "provider": null,
  "response_time_ms": 0.5
}
```

Routes are STRUCTURED_CURRICULUM, STRUCTURED_GRADING, RAG_REGULATION or UNKNOWN.
Provider is gemini/ollama only if generation was invoked, otherwise null (not
the configured-but-unused provider). SourceCitation schema explicitly includes
document_id, title, page_number, source_url, provenance_type, program, cohort,
version and effective_date. Unavailable metadata remains null. No evidence
chunks, debug metadata, tokens, retries, hidden reasoning or prompt is exposed.
The generated OpenAPI at /docs and /openapi.json is authoritative.

## Integration and execution

```text
HTTP → Pydantic validation → ChatApplicationService
     → unchanged AcademicAdvisorService → existing router/structured/RAG services
     → safe public response projection
```

The route and dependency use sync `def`, which installed FastAPI dispatches via
Starlette's thread pool. No sync inference is invoked on the event loop.
The application owns one lazy runtime. It initializes manifest/structured data
on first chat; vector storage/embeddings on first retrieval; generator only on
first generation. Structured and unknown requests need no provider key/network.
State caches clients and static data, not conversation history or answers.

One worker is recommended for this laptop demo. A worker-thread lock serializes
chat calls to protect shared sync clients and provider diagnostic state. Health
continues to respond during a long generation call, as covered by an API test.
This is not a public high-concurrency deployment: queued requests consume worker
capacity and have no bounded queue/cancellation policy. Client disconnect does
not stop an already-running synchronous provider request. No extra deadline
pretending to cancel the worker was added. Provider timeouts and bounded retry
remain unchanged; total Gemini time may approach three 60-second attempts plus
two bounded waits and initialization/queue time. response_time_ms includes time
inside the application service, including initialization/lock wait, not full
client network time. Operational logs measure the HTTP handler separately.

## Safe error behavior

| HTTP | Meaning |
|---|---|
| 200 | Answer or unchanged advisor safe refusal |
| 422 | Missing/invalid/blank/overlength message or invalid schema |
| 429 | Confidently classified provider rate/quota limit |
| 503 | Provider/auth/model unavailable or retrieval dependency unavailable |
| 504 | Provider timeout |
| 502 | Generation validation error that escapes the existing service fallback |
| 500 | Unexpected internal/configuration failure |

Errors return only `{"detail":"Vietnamese safe message"}`. Authentication and
model failures deliberately share the public provider-unavailable message.
No raw provider error, internal path, exception name or stack trace is exposed.
The advisor already converts malformed/citation/concrete-value rejections into
a safe refusal (HTTP 200); this behavior is preserved, not changed to 502.
No automatic provider failover is implemented.

Each response has a server-generated UUID X-Request-ID. Incoming IDs are not
trusted/reused. Safe operational fields are request ID, route when available,
provider, HTTP status, elapsed time and controlled error category; failed calls
may have unknown route. User messages, prompt/evidence and secrets are not logged.
Provider retry logs contain whitelisted status/category only.

CORS keeps the existing CORS_ORIGINS JSON-list setting. Defaults are
http://localhost:5173 and http://127.0.0.1:5173, no credentials, GET/POST,
Content-Type permitted and X-Request-ID exposed to the frontend. No wildcard
credential combination. `/health` remains liveness only; no expensive generation
or quota-consuming readiness check is added.

## Privacy and configuration

Gemini RAG sends question, prompt instructions and selected retrieved evidence
externally. Retrieval, embeddings, Chroma, raw corpus, full evaluation datasets
and curriculum CSV remain local. Secrets are not model content (the API key is
used only for authentication). Public academic data only; review the existing
Gemini privacy/terms note in architecture.md before any sensitive-data use.

Run from repository root so configured relative data paths resolve correctly.
New settings: CHAT_MAX_MESSAGE_LENGTH and DATASET_MANIFEST_PATH. Existing provider,
model, key, timeout, retry, embedding and vector settings are preserved. The .env
file is ignored and was not edited. No dependencies were added in Phase 5.

## Verification and limitations

Tests cover four route types, real advisor with mocked RAG providers, deterministic
structured answers without LLM/retrieval, unsupported fallback, repeated stateless
requests, source preservation, unsafe model output refusal, invalid input/JSON/
UTF-8, errors, non-blocking health, CORS, request IDs and OpenAPI. Ordinary tests
use no live model services. Optional scripts/smoke_chat_api.py makes five ASGI
HTTP requests against real local data/providers; it is not a new quality eval or
a real TCP/browser test. See phase5_api_smoke_results.json for observed responses.

Phase 5 verification: targeted API/advisor/provider/routing/retrieval/evaluation
suite 183 passed; full backend suite 255 passed, no failures or skips.
compileall, pip check and git diff --check passed (Git CRLF notices only).
Routing remained 36/36. Retrieval remained Hit@1 0.771429, Hit@3 0.971429,
Hit@5 1.0, MRR 0.864286 and FactRecall@5 1.0.

Live-provider ASGI smoke results (response_time_ms, not network wall time):

| Case | HTTP | Route | Provider | Time ms | Sources |
|---|---:|---|---|---:|---:|
| ans-curr-01 | 200 | STRUCTURED_CURRICULUM | null | 5.913 | 1 |
| ans-grade-01 | 200 | STRUCTURED_GRADING | null | 0.184 | 1 |
| ans-rag-01 | 200 | RAG_REGULATION | gemini | 10685.346 | 3 |
| ans-rag-05 | 200 | RAG_REGULATION | gemini | 3305.296 | 3 |
| ans-unknown-01 | 200 | UNKNOWN | null | 0.201 | 0 |

High-level manual check: curriculum code/semester/credits reflect local data;
grading preserves the unverified-provenance warning; RAG states seven graduation
conditions and the 5,0 passing threshold with valid source markers; unsupported
personal-credit calculation refuses safely. This smoke does not establish a new
quality score or validate the grading source independently.

Created: api/dependencies.py, api/errors.py, api/routes/chat.py, schemas/chat.py,
services/chat.py, tests/api/test_chat.py, scripts/smoke_chat_api.py, this document
and three Phase 5 artifacts. Modified in this phase: api/router.py, main.py,
core/config.py, .env.example, .gitignore, README.md and architecture.md. Earlier
uncommitted Phase 4.9/4.9.1 changes were preserved. No dependency, commit or push
was added. New example Gemini model is the verified 3.1 candidate; application
defaults and the user's local .env remain unchanged.

Frontend integration can start against this contract after approval. Frontend,
authentication, persistent history, WebSocket, uploads, readiness probes and
automatic failover remain outside this phase. Provider long-tail latency/quota,
single-worker serialization and existing deterministic evaluator limitations
still apply. API suitability is for the local MVP demo, not public production.
