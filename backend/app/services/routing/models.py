from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class QueryRoute(StrEnum):
    STRUCTURED_CURRICULUM = "STRUCTURED_CURRICULUM"
    STRUCTURED_GRADING = "STRUCTURED_GRADING"
    RAG_REGULATION = "RAG_REGULATION"
    UNKNOWN = "UNKNOWN"


class RoutingResult(BaseModel):
    """Explainable route decision without fabricated probability values."""

    model_config = ConfigDict(frozen=True)

    route: QueryRoute
    reason: str = Field(min_length=1)
    normalized_query: str
