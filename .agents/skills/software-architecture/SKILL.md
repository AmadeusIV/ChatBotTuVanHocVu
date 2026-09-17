---
name: software-architecture
description: Use when analyzing, designing, reviewing, or changing the software architecture of the Academic Advising Chatbot.
---

# Software Architecture

## Purpose

Use this skill when making architectural decisions for the Academic Advising
Chatbot.

## Project Context

This is a university Software Engineering project.

Architecture must be:

- understandable
- maintainable
- testable
- demonstrable
- explainable during project defense

Do not introduce enterprise complexity without a clear benefit.

## Core Architecture

Frontend
→ Backend API
→ Application Services
→ RAG Service
→ Retrieval / LLM / Databases

Document ingestion:

Document
→ Parser
→ Cleaner
→ Chunker
→ Metadata
→ Embedding
→ Vector Store

## Design Priorities

Prioritize:

1. correctness
2. reliability
3. separation of concerns
4. testability
5. maintainability
6. simplicity

## Boundaries

Keep clear boundaries between:

- UI
- API
- business logic
- RAG logic
- database access
- LLM provider
- vector database
- document processing

## Decision Rules

Before adding a new component:

1. identify the problem it solves
2. determine whether an existing component already solves it
3. evaluate complexity
4. evaluate testing impact
5. evaluate presentation/explainability

## Avoid Overengineering

Do not introduce:

- microservices
- event buses
- distributed queues
- complex DDD layers
- multiple databases
- agent frameworks

unless requirements justify them.

A modular monolith is usually preferable for this project.

## Architecture Review

When reviewing architecture, evaluate:

- coupling
- cohesion
- dependency direction
- duplicated responsibility
- provider coupling
- testability
- failure handling
- security
- maintainability

## Major Changes

Before a major architectural change:

1. inspect the repository
2. explain current architecture
3. identify the problem
4. propose alternatives
5. discuss trade-offs
6. recommend the simplest appropriate option
7. list affected files

Do not modify code during architectural review unless explicitly asked.

## Documentation

Keep architecture documentation consistent with the code.

When appropriate, maintain:

- component diagram
- sequence diagram
- deployment diagram
- API boundaries
- data-flow explanation