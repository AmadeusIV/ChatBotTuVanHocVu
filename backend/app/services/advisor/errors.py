class AdvisorError(RuntimeError):
    """Base error for the service-level advising pipeline."""


class AdvisorProviderUnavailableError(AdvisorError):
    """Raised when the configured local LLM cannot be reached or used."""


class AdvisorTimeoutError(AdvisorError):
    """Raised when local answer generation exceeds its configured timeout."""


class MalformedAdvisorResponseError(AdvisorError):
    """Raised when the LLM response is empty or exposes reasoning markers."""

    failure_code = "other_generation_failure"


class EmptyFinalContentError(MalformedAdvisorResponseError):
    """Raised when Ollama completes without final answer content."""

    failure_code = "empty_final_content"


class ResponseCleanlinessError(MalformedAdvisorResponseError):
    """Raised when final content exposes internal or fabricated source text."""

    failure_code = "response_cleanliness_rejection"


class CitationValidationError(MalformedAdvisorResponseError):
    """Raised when a RAG answer has missing or invalid evidence markers."""

    failure_code = "citation_validation_rejection"


class ConcreteValueValidationError(MalformedAdvisorResponseError):
    """Raised when a concrete answer value is absent from supplied evidence."""

    failure_code = "concrete_value_validation_rejection"


class AdvisorRetrievalUnavailableError(AdvisorError):
    """Raised when embeddings or local vector storage cannot serve retrieval."""
