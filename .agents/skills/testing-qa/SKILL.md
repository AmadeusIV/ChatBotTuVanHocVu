---
name: testing-qa
description: Use when creating, running, reviewing, or improving software tests and RAG quality evaluation for the Academic Advising Chatbot.
---

# Testing and QA

## Purpose

Use this skill when creating, improving, reviewing, or executing tests for the
Academic Advising Chatbot.

## Goal

Testing must cover both traditional software behavior and RAG quality.

## Test Layers

### Unit Tests

Test isolated components such as:

- text cleaning
- chunking
- metadata handling
- prompt building
- request validation
- query preprocessing

### Integration Tests

Test interactions such as:

- document ingestion
- indexing
- retrieval
- vector store integration
- RAG pipeline
- API endpoints

### RAG Evaluation

Test:

- retrieval relevance
- answer faithfulness
- source correctness
- answer relevance
- hallucination behavior

## External Providers

Avoid paid API calls in ordinary unit tests.

Use mocks or fakes for:

- LLM providers
- embedding providers
- external APIs

Keep a smaller optional integration suite for real providers if needed.

## Test Quality

Tests should be:

- deterministic where possible
- independent
- readable
- focused
- fast enough for regular development

Avoid tests that merely duplicate implementation details.

## Bug Fix Workflow

When fixing a bug:

1. reproduce the bug
2. write or identify a failing test when practical
3. apply the smallest fix
4. rerun the failing test
5. run related tests
6. run the broader suite when appropriate

## RAG Test Dataset

Maintain questions representing categories such as:

- course prerequisites
- credit requirements
- GPA rules
- academic warnings
- course registration
- graduation requirements
- retaking courses
- academic procedures

Include difficult cases:

- insufficient evidence
- ambiguous questions
- conflicting documents
- similar regulations
- outdated documents

## Reporting

After test execution, report:

- tests run
- passed
- failed
- skipped
- reasons for skipped tests
- remaining risks

Never say tests passed if they were not executed.