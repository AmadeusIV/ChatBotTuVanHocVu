from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.services.advisor.models import SourceCitation
from app.services.routing.models import QueryRoute


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    message: str = Field(strict=True, min_length=1, description="Câu hỏi học vụ bằng tiếng Việt.")

    @field_validator("message")
    @classmethod
    def trim_message(cls, value: str) -> str:
        value = value.strip()
        if not value or any(0xD800 <= ord(character) <= 0xDFFF for character in value):
            raise ValueError("Câu hỏi phải chứa văn bản Unicode hợp lệ.")
        return value


class ChatResponse(BaseModel):
    answer: str
    route: QueryRoute
    sources: tuple[SourceCitation, ...] = ()
    provider: Literal["gemini", "ollama"] | None = Field(
        default=None, description="Provider thực sự được gọi; null nếu không cần LLM."
    )
    response_time_ms: float = Field(ge=0)


class APIErrorResponse(BaseModel):
    detail: str
