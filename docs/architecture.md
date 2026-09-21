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

The curriculum is kept structured and is not converted into text chunks.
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
