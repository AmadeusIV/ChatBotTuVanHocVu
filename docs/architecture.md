# MVP Architecture

Status: **Accepted**

## Scope

- Institution: Van Lang University
- Faculty: Faculty of Mechanical, Electrical and Computer Engineering
- Program: Software Engineering
- Documents: 3–5 verified PDF, DOCX, or TXT academic documents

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

