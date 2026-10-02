from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request

from app.api.dependencies import get_chat_service
from app.core.config import Settings, get_settings
from app.schemas.chat import APIErrorResponse, ChatRequest, ChatResponse
from app.services.chat import ChatApplicationService

router = APIRouter(prefix="/api", tags=["chat"])


@router.post("/chat", response_model=ChatResponse, responses={
    code: {"model": APIErrorResponse} for code in (422, 429, 500, 502, 503, 504)
})
def chat(
    payload: ChatRequest, request: Request,
    settings: Annotated[Settings, Depends(get_settings)],
    service: Annotated[ChatApplicationService, Depends(get_chat_service)],
) -> ChatResponse:
    """Stateless advising; sync handler is executed by FastAPI's thread pool."""
    if len(payload.message) > settings.chat_max_message_length:
        raise HTTPException(422, "Câu hỏi vượt quá độ dài cho phép.")
    request.state.provider = settings.llm_provider
    result = service.answer(payload.message)
    request.state.route_type = result.route.value
    request.state.provider = result.provider
    return result
