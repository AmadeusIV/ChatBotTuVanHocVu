---
name: python-fastapi-backend
description: Use when implementing, debugging, testing, reviewing, or refactoring the Python and FastAPI backend of the Academic Advising Chatbot.
---

# Python FastAPI Backend Engineering

## Purpose

Use this skill when implementing, debugging, reviewing, or refactoring the
Python backend of the Academic Advising Chatbot.

## Preferred Stack

- Python 3.11+
- FastAPI
- Pydantic
- Uvicorn
- pytest

## Architecture

Prefer:

API Route
→ Application Service
→ Domain / RAG Service
→ Repository / External Provider

Routes should be thin.

Do not place retrieval, database, or LLM logic directly inside route handlers.

## Suggested Modules

backend/app/

- api/
- core/
- schemas/
- models/
- services/
- repositories/
- rag/
- main.py

Respect an existing reasonable structure instead of forcing this layout.

## Python Rules

Use:

- type hints
- clear function signatures
- descriptive names
- small functions
- explicit error handling
- dependency injection when useful

Avoid:

- giant modules
- mutable global state
- magic constants
- duplicated logic
- unnecessary classes

## Pydantic

Use Pydantic for:

- request validation
- response schemas
- settings
- configuration validation

Do not expose internal database objects directly as API responses.

## Error Handling

Handle:

- invalid requests
- unsupported files
- document parsing failures
- embedding provider failures
- LLM provider failures
- vector database failures
- database failures

Return user-friendly HTTP errors.

Do not expose raw internal stack traces to clients.

## Async Rules

Use async only where it provides real benefit.

Do not mix blocking operations into async endpoints without considering their
impact.

## Security

Never commit:

- API keys
- passwords
- tokens
- .env files

Validate file uploads.

Restrict accepted file types.

Do not execute uploaded files.

## Testing

For important backend behavior:

1. add unit tests
2. add API tests when relevant
3. mock paid external services where appropriate
4. run tests
5. fix failures

Do not claim an endpoint works without testing it.

## Completion Report

Always state:

- files created
- files modified
- endpoints changed
- tests run
- results
- unresolved issues