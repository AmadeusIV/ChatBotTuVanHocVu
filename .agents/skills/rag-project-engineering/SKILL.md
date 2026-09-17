---
name: rag-project-engineering
description: Use when designing, implementing, debugging, evaluating, or improving the RAG system for the Academic Advising Chatbot project.
---

# RAG Project Engineering

## Purpose

Use this skill when designing, implementing, debugging, evaluating, or improving
the RAG system for the Academic Advising Chatbot project.

The project answers university academic questions using official academic
documents.

## Core Principle

Retrieved official documents are the primary source of truth.

The LLM must not invent:

- academic regulations
- prerequisites
- deadlines
- credit requirements
- GPA rules
- graduation requirements
- university procedures

If evidence is insufficient, explicitly state that the available documents do
not contain enough information.

## Standard Pipeline

Documents
→ Parsing
→ Cleaning
→ Chunking
→ Metadata
→ Embedding
→ Vector Store
→ Retrieval
→ Context Selection
→ Prompt Construction
→ LLM
→ Answer
→ Source Citation

## Development Strategy

Always build a simple baseline first.

Baseline:

1. parse documents
2. split into chunks
3. generate embeddings
4. store vectors
5. retrieve top-k chunks
6. pass retrieved context to the LLM
7. return answer with sources

Do not add advanced techniques before measuring the baseline.

Advanced techniques include:

- reranking
- hybrid search
- query expansion
- multi-query retrieval
- semantic chunking
- agentic retrieval

Introduce them only when evaluation indicates a real problem.

## Document Processing

Preserve useful metadata:

- document_id
- document_name
- page_number
- section
- source
- document_type
- published_date
- effective_date
- version
- chunk_id

Never fabricate missing metadata.

## Chunking

Evaluate:

- chunk size
- chunk overlap
- semantic coherence
- headings
- tables
- page boundaries
- retrieval quality

Make chunking parameters configurable.

Prefer preserving semantic structure over arbitrary character splitting.

## Retrieval

Inspect:

- top_k
- similarity threshold
- metadata filtering
- duplicate chunks
- missing evidence
- irrelevant evidence

Do not treat retrieval quality as equivalent to answer quality.

## Generation

The prompt should enforce:

1. answer from provided context
2. do not invent missing facts
3. mention insufficient information when necessary
4. cite retrieved sources
5. acknowledge conflicting documents when present

## Evaluation

Maintain a representative evaluation dataset.

Measure when appropriate:

- retrieval precision
- retrieval recall
- answer correctness
- answer relevance
- faithfulness
- context relevance
- citation accuracy
- hallucination rate
- latency

Record configuration and results for experiments.

## Workflow

Before changing RAG behavior:

1. inspect current implementation
2. identify the weakness
3. propose a hypothesis
4. make the smallest change
5. test it
6. evaluate quality
7. compare with the baseline
8. report results

Do not claim an improvement without evidence.