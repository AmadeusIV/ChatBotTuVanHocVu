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

Use a local modular monolith:

```text
React frontend
  → FastAPI API
  → Application services
  → RAG service
  → Ollama / Chroma / local documents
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

Only the regulation branch uses LangChain. Its chain is
`ChatPromptTemplate → ChatOllama → StrOutputParser`. `ChatOllama` uses the
environment-selected local model and `reasoning=False`, so Qwen thinking output
is disabled through the supported provider option. Empty output or reasoning
markers are rejected rather than cleaned with brittle string manipulation.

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
