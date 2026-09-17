---
name: langchain-engineering
description: Use when implementing, reviewing, debugging, or refactoring LangChain components and workflows in the Academic Advising Chatbot.
---

# LangChain Engineering

## Purpose

Use this skill when implementing or reviewing LangChain-related code for the
Academic Advising Chatbot.

## Principle

Use LangChain where it reduces boilerplate or improves composability.

Do not use LangChain abstractions simply because they exist.

The architecture must remain understandable for a Software Engineering student
and explainable during project defense.

## Component Separation

Keep these responsibilities separate:

- document loaders
- text splitters
- embeddings
- vector stores
- retrievers
- prompts
- LLM clients
- chains
- evaluation
- configuration

Avoid putting the entire RAG pipeline into one file.

## Provider Independence

Where reasonable, keep interfaces configurable for:

- LLM provider
- embedding provider
- vector store

Do not create unnecessary abstraction layers for providers that are unlikely to
change.

## Configuration

Configuration should be centralized.

Use environment variables for:

- API keys
- model names
- endpoint URLs
- vector database configuration

Never hard-code secrets.

## Prompt Management

Keep prompts outside API route handlers.

Prefer reusable prompt templates.

Prompts should clearly define:

- assistant role
- retrieved context
- user question
- grounding constraints
- fallback behavior
- citation behavior

## LangChain Version Awareness

LangChain APIs change frequently.

Before using an unfamiliar API:

1. inspect the installed package version
2. verify the API against documentation or package source if needed
3. avoid using deprecated interfaces

Do not invent imports or classes.

## Implementation Style

Prefer explicit code.

Avoid deeply nested chains that are difficult to debug.

Important RAG steps should be observable and testable independently.

## Debugging

When debugging a LangChain pipeline:

1. identify the failing component
2. inspect its input
3. inspect its output
4. test the component independently
5. verify package versions
6. apply the smallest fix

Do not rewrite the entire chain unless necessary.

## Completion Report

After implementation, report:

- components added
- LangChain abstractions used
- why they were chosen
- files modified
- tests executed
- known limitations