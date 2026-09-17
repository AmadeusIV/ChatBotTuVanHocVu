# AGENTS.md

## 1. Project Overview

This repository contains a Software Engineering university project:

**Academic Advising Chatbot using LLM, RAG, and LangChain**

The system is intended to answer academic-related questions for university students based primarily on official academic documents.

The chatbot should support questions related to topics such as:

* academic regulations
* course registration
* prerequisites
* credits
* GPA
* academic warnings
* retaking courses
* grade improvement
* graduation requirements
* academic policies
* program curriculum
* academic procedures

This is a **Software Engineering project**, not only an AI demo.

The project must therefore prioritize:

1. correctness
2. reliability
3. maintainability
4. testability
5. explainability
6. simplicity

Avoid unnecessary complexity.

---

## 2. Main Objective

Build a reliable academic advising chatbot using:

* Large Language Models
* Retrieval-Augmented Generation
* LangChain
* Python
* FastAPI
* Vector Database
* REST API
* modern frontend technologies

The chatbot must answer questions primarily from trusted academic documents.

The system must minimize hallucinations and should provide sources whenever possible.

---

## 3. Core System Architecture

The expected high-level architecture is:

```text
User
  ↓
Frontend
  ↓
Backend API
  ↓
RAG Service
  ↓
Query Processing
  ↓
Retriever
  ↓
Vector Database
  ↓
Relevant Context
  ↓
Prompt Construction
  ↓
LLM
  ↓
Answer + Sources
  ↓
Frontend
```

Document ingestion pipeline:

```text
Academic Documents
        ↓
Document Loader
        ↓
Text Extraction
        ↓
Cleaning
        ↓
Chunking
        ↓
Metadata Enrichment
        ↓
Embedding
        ↓
Vector Database
```

Do not bypass the retrieval layer unless explicitly required.

---

## 4. Technology Direction

Preferred technologies:

### Backend

* Python 3.11+
* FastAPI
* Pydantic
* Uvicorn

### AI / RAG

* LangChain
* configurable LLM provider
* configurable embedding provider
* vector database

Potential vector databases include:

* Chroma
* FAISS
* pgvector
* Qdrant

Do not introduce multiple vector databases unless required.

### Database

Prefer:

* PostgreSQL

Use relational storage when structured data is needed.

### Testing

Prefer:

* pytest

### Configuration

Use:

* `.env`
* environment variables
* centralized settings/configuration

Never hard-code API keys, passwords, tokens, or credentials.

---

## 5. General Engineering Rules

Before modifying code:

1. inspect the relevant files
2. understand the existing architecture
3. identify dependencies
4. determine the smallest appropriate change

Do not rewrite working code unnecessarily.

Do not modify unrelated files.

Do not introduce dependencies without a clear reason.

Prefer simple implementations over clever implementations.

Avoid premature optimization.

Keep components modular and testable.

---

## 6. Code Quality Rules

Code should prioritize readability.

Use:

* meaningful variable names
* meaningful function names
* Python type hints
* small functions
* clear module boundaries
* explicit interfaces
* structured error handling
* useful logging

Avoid:

* giant files
* giant functions
* excessive inheritance
* duplicated code
* magic numbers
* hidden side effects
* global mutable state
* unnecessary abstraction

If a function becomes difficult to understand, split it.

---

## 7. Project Structure

Prefer a structure similar to:

```text
project-root/
│
├── AGENTS.md
├── README.md
├── .env.example
├── requirements.txt
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   │   ├── document/
│   │   │   ├── rag/
│   │   │   ├── retrieval/
│   │   │   ├── embedding/
│   │   │   └── llm/
│   │   └── main.py
│   │
│   └── tests/
│
├── frontend/
│
├── data/
│   ├── raw/
│   ├── processed/
│   └── evaluation/
│
├── scripts/
│
└── docs/
```

Do not force this structure if the repository already has a reasonable structure.

Respect the current architecture unless there is a strong reason to change it.

---

## 8. RAG Engineering Rules

The RAG pipeline is a core part of this project.

Whenever working on RAG, consider:

* document quality
* parsing quality
* chunk size
* chunk overlap
* document structure
* metadata quality
* embedding model
* retrieval strategy
* top_k
* similarity threshold
* filtering
* reranking
* prompt construction
* context length
* source attribution
* evaluation

Do not assume default parameters are optimal.

Important RAG parameters should be configurable.

---

## 9. Document Processing Rules

Academic documents may include:

* PDF
* DOCX
* TXT
* structured data
* academic regulations
* curriculum documents
* official announcements

When processing documents:

* preserve source information
* preserve page numbers when possible
* preserve headings when possible
* preserve document version when available
* preserve document category
* remove obvious noise
* avoid destroying semantic structure

Do not blindly split documents by character count when semantic boundaries are available.

---

## 10. Chunking Rules

Chunking should be configurable.

Potential parameters include:

* chunk size
* chunk overlap
* separators
* semantic boundaries

Do not hard-code chunking parameters inside business logic.

Chunk metadata should include useful information such as:

```text
document_id
document_name
page_number
section
chunk_id
source
document_type
```

If a field is unavailable, do not fabricate it.

---

## 11. Embedding Rules

Embedding logic must be isolated from other modules.

The embedding provider should be configurable.

Do not directly couple retrieval logic to one embedding vendor unless necessary.

Embedding operations should handle:

* empty text
* invalid input
* provider errors
* rate limits
* retryable errors

Do not silently ignore failures.

---

## 12. Vector Database Rules

Vector store access should be abstracted behind a clear service or repository interface.

The system should support:

* indexing
* similarity search
* metadata storage
* metadata filtering
* deletion or re-indexing when necessary

Avoid unnecessary vector database abstractions if only one implementation is being used.

---

## 13. Retrieval Rules

Retrieval is critical.

When implementing or changing retrieval, evaluate:

* retrieval precision
* retrieval recall
* top_k
* similarity threshold
* irrelevant chunks
* duplicated chunks
* missing evidence
* query quality

Start with a simple baseline.

Only add:

* hybrid search
* query expansion
* reranking
* multi-query retrieval

when evaluation indicates that the simpler approach is insufficient.

Do not add complexity without evidence.

---

## 14. LLM Rules

The LLM must not be treated as the primary source of truth for academic policies.

The main knowledge source should be retrieved academic documents.

The generation layer must:

1. answer using retrieved context
2. avoid unsupported claims
3. clearly indicate uncertainty
4. provide source references when possible
5. avoid inventing policies, rules, requirements, or deadlines

If context is insufficient, the chatbot should respond with a message similar to:

> Xin lỗi, tôi chưa tìm thấy đủ thông tin trong các tài liệu học vụ hiện có để trả lời chính xác câu hỏi này.

Do not fill missing academic information using general model knowledge unless explicitly allowed.

---

## 15. Prompt Engineering Rules

Prompts should clearly define:

* system role
* retrieved context
* user question
* answer constraints
* source citation requirements
* fallback behavior

Prompt logic should be separated from API route logic.

Do not embed large prompts directly inside route handlers.

Store prompts in reusable modules or templates.

---

## 16. LangChain Rules

Use LangChain only where it adds real value.

Prefer modular components.

Keep these responsibilities separate:

* loaders
* splitters
* embeddings
* vector stores
* retrievers
* prompt templates
* LLM providers
* chains
* evaluation

Avoid creating a highly abstract LangChain architecture that is difficult to understand.

The project must remain explainable during the final defense.

Do not use advanced LangChain abstractions simply because they exist.

---

## 17. API Design Rules

API routes should be thin.

Business logic belongs in services.

Example:

```text
API Route
   ↓
Application Service
   ↓
RAG Service
   ↓
Retriever / LLM / Database
```

Use Pydantic models for:

* request validation
* response schemas
* configuration

Return meaningful HTTP status codes.

Handle exceptions consistently.

---

## 18. Error Handling

External dependencies may fail.

Handle failures for:

* LLM providers
* embedding providers
* vector databases
* relational databases
* document parsing
* file uploads

Do not expose internal stack traces to end users.

Log technical details appropriately.

Return user-friendly errors from the API.

---

## 19. Logging Rules

Add logging for important events such as:

* document ingestion
* indexing
* retrieval
* LLM requests
* provider failures
* unexpected exceptions

Do not log:

* API keys
* passwords
* authentication tokens
* sensitive secrets

Avoid excessive logging.

---

## 20. Security Rules

Never commit:

* `.env`
* API keys
* access tokens
* private credentials

Use `.env.example` for configuration examples.

Validate uploaded files.

Limit supported file types.

Do not execute uploaded content.

Sanitize file names where needed.

Do not trust client input.

---

## 21. Testing Rules

New important functionality should include tests.

Tests may include:

### Unit Tests

* chunking
* metadata handling
* text cleaning
* query processing
* prompt building
* validation

### Integration Tests

* document ingestion
* vector indexing
* retrieval
* RAG pipeline
* API endpoints

### Evaluation Tests

* retrieval quality
* answer relevance
* faithfulness
* hallucination behavior

Use mocks for external providers when appropriate.

Do not depend on paid LLM API calls for every unit test.

---

## 22. Testing Workflow

When implementing a feature:

1. inspect current tests
2. implement the feature
3. add or update tests
4. run relevant tests
5. fix failures
6. run broader tests when appropriate

Never claim that code works without evidence.

If tests cannot be executed, explicitly state why.

---

## 23. RAG Evaluation Rules

The quality of the chatbot must be measurable.

Create an evaluation dataset containing:

* question
* expected answer or expected facts
* expected source
* question category

Potential evaluation dimensions:

* answer correctness
* answer relevance
* faithfulness
* context relevance
* context precision
* context recall
* source accuracy
* hallucination rate
* latency

Do not claim that one RAG configuration is better without evidence.

---

## 24. Experimentation Rules

For experiments involving:

* chunk size
* overlap
* top_k
* embeddings
* reranking
* similarity threshold

record:

* configuration
* dataset
* metric
* result

Keep experiments reproducible.

Do not change multiple important variables simultaneously unless required.

---

## 25. Database Rules

Use the relational database for structured application data.

Potential entities may include:

* users
* documents
* document metadata
* chat sessions
* messages
* feedback
* evaluation results

Do not store large raw documents inside relational tables unless there is a clear reason.

Keep vector storage and relational storage responsibilities clear.

---

## 26. Frontend Rules

Frontend should prioritize clarity and usability.

Important UI features may include:

* chat interface
* source display
* loading state
* error state
* document references
* feedback mechanism

Do not over-engineer the frontend.

The academic chatbot is the primary feature.

---

## 27. Source Citation Rules

Whenever possible, final chatbot answers should include sources.

Source information may contain:

* document name
* page
* section
* URL
* document type

Source information must come from actual retrieved metadata.

Never fabricate citations.

---

## 28. Academic Domain Rules

Academic advising information can affect student decisions.

Therefore:

* prioritize official documents
* distinguish verified information from uncertain information
* avoid absolute claims without evidence
* do not invent deadlines
* do not invent prerequisites
* do not invent credit requirements
* do not invent academic regulations

When conflicting documents are retrieved, do not silently select one.

Surface the conflict or prioritize a clearly newer/official version if metadata supports that decision.

---

## 29. Versioning of Documents

If multiple versions of the same academic regulation exist:

prefer the newest valid official document only when version/date metadata confirms it.

Do not infer that a file is newer based only on file order.

Preserve:

* effective date
* published date
* document version

when available.

---

## 30. Git Rules

Make changes in logical units.

Before large modifications:

1. inspect repository state
2. understand affected modules
3. identify the intended change

Avoid mixing unrelated changes.

Do not modify generated files unnecessarily.

Do not delete user code unless required and justified.

---

## 31. Refactoring Rules

Refactor when there is clear benefit.

Do not refactor unrelated areas while implementing a feature.

When refactoring:

* preserve behavior
* run tests
* explain architectural changes
* avoid unnecessary public API changes

---

## 32. Dependency Rules

Before adding a dependency:

1. check whether the project already has an equivalent dependency
2. determine whether the standard library is sufficient
3. evaluate maintenance impact

Avoid unnecessary libraries.

Keep dependencies minimal.

---

## 33. Performance Rules

Do not optimize prematurely.

However, be aware of:

* repeated embedding requests
* repeated document parsing
* unnecessarily large context
* duplicated vector indexing
* excessive LLM calls
* inefficient database queries

Cache only when there is a clear benefit.

---

## 34. Cost Awareness

External LLM and embedding APIs may incur cost.

Avoid unnecessary provider calls.

During testing:

* prefer mocks
* use small datasets
* avoid repeatedly embedding unchanged documents

Make cost-sensitive behavior configurable when reasonable.

---

## 35. Documentation Rules

Important modules should be documented.

Maintain:

* README
* setup instructions
* environment configuration
* architecture explanation
* API documentation
* RAG pipeline documentation
* testing instructions

Documentation must reflect actual implementation.

Do not document features that do not exist.

---

## 36. Software Engineering Documentation

When requested, assist with:

* Problem Statement
* Objectives
* Scope
* Functional Requirements
* Non-functional Requirements
* Use Cases
* User Stories
* System Architecture
* Component Diagram
* Sequence Diagram
* Activity Diagram
* Database Design
* API Design
* Testing Plan
* Evaluation Plan
* Deployment Architecture

Keep documentation consistent with the repository.

---

## 37. Student Project Constraint

This is a university project.

Prefer solutions that are:

* understandable
* demonstrable
* maintainable
* explainable during presentation

Avoid enterprise complexity unless there is a clear academic benefit.

A smaller system that is well-designed and evaluated is preferable to a large system that cannot be explained.

---

## 38. Before Implementing a Major Feature

For major changes, first inspect the repository.

Unless explicitly told to implement immediately, report:

1. current implementation
2. affected components
3. proposed solution
4. files to modify
5. new files to create
6. dependencies required
7. risks or trade-offs

Then implement after approval when appropriate.

---

## 39. After Implementing a Task

Always summarize:

1. what was implemented
2. files created
3. files modified
4. important design decisions
5. tests executed
6. test results
7. remaining limitations

Do not claim success if tests fail.

---

## 40. Debugging Workflow

When debugging:

1. reproduce the issue
2. inspect logs/errors
3. identify likely root cause
4. verify the hypothesis
5. apply the smallest fix
6. run relevant tests
7. confirm the issue is resolved

Do not randomly modify code hoping to fix the issue.

---

## 41. Code Review Workflow

When asked to review code, evaluate:

* correctness
* maintainability
* security
* error handling
* duplication
* architecture
* performance
* test coverage
* RAG-specific risks
* hallucination risks

Prioritize findings by impact.

Do not modify files during review unless explicitly asked.

---

## 42. RAG Review Checklist

When reviewing the RAG system, inspect:

### Data

* document quality
* parsing
* metadata
* duplicate content

### Chunking

* chunk size
* overlap
* semantic coherence

### Embedding

* model suitability
* language compatibility
* dimension consistency

### Retrieval

* top_k
* threshold
* irrelevant context
* missing context

### Generation

* prompt quality
* grounding
* hallucination
* citation

### Evaluation

* representative questions
* measurable metrics
* reproducibility

---

## 43. Vietnamese Language Requirement

The main chatbot user language is Vietnamese.

The system should correctly handle Vietnamese academic questions.

Default user-facing chatbot answers should be Vietnamese unless another language is explicitly requested.

Code identifiers should remain in English.

Technical documentation may be English or Vietnamese depending on the task.

---

## 44. Development Priority

Prioritize development in this order:

```text
1. Project architecture
2. Configuration
3. Document ingestion
4. Text processing
5. Chunking
6. Embedding
7. Vector storage
8. Retrieval
9. RAG generation
10. Source citation
11. API
12. Frontend
13. Testing
14. RAG evaluation
15. Optimization
16. Deployment
17. Documentation
```

Do not attempt to build everything at once.

---

## 45. Baseline First Principle

Always establish a simple working baseline before adding advanced techniques.

Example:

```text
Basic RAG
   ↓
Evaluate
   ↓
Identify weakness
   ↓
Improve one component
   ↓
Evaluate again
```

Do not immediately add:

* reranking
* agents
* graph workflows
* query decomposition
* hybrid retrieval

without identifying a need.

---

## 46. No Hallucinated Implementation

Never claim:

* a test passed when it was not run
* an endpoint works when it was not tested
* a library supports a feature without verification
* a configuration exists when it does not
* a file was modified when it was not

Be explicit about uncertainty.

---

## 47. Final Principle

For every technical decision, optimize for:

```text
Correctness
    ↓
Reliability
    ↓
Explainability
    ↓
Maintainability
    ↓
Testability
    ↓
Simplicity
```

Avoid unnecessary complexity.

The goal is not to build the most complicated chatbot.

The goal is to build a well-engineered, measurable, reliable academic advising chatbot that can be clearly explained and defended as a Software Engineering project.

## Project Skills

This repository provides project-specific skills under `.agents/skills/`.

Available skills include:

- `rag-project-engineering`
- `langchain-engineering`
- `python-fastapi-backend`
- `testing-qa`
- `software-architecture`

Use the relevant project skill whenever a task clearly matches its scope.

For tasks involving multiple areas, multiple skills may be used when appropriate.

Skills provide specialized workflows and technical guidance.

`AGENTS.md` remains the authoritative source for repository-wide policies,
constraints, architecture principles, security rules, and engineering standards.

Do not duplicate the full skill instructions inside `AGENTS.md`.