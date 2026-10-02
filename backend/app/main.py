import logging
import time
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import Settings, load_settings
from app.core.logging import configure_logging
from app.api.errors import advisor_error_handler, request_validation_handler
from app.services.advisor.errors import AdvisorError
from app.services.chat import ChatApplicationService


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create the FastAPI application with explicit configuration."""
    app_settings = settings or load_settings()
    configure_logging(app_settings.log_level)

    application = FastAPI(
        title=app_settings.app_name,
        version=app_settings.app_version,
    )
    application.state.settings = app_settings
    application.state.chat_service = ChatApplicationService(app_settings)
    application.add_exception_handler(AdvisorError, advisor_error_handler)
    application.add_exception_handler(RequestValidationError, request_validation_handler)

    @application.middleware("http")
    async def request_context(request: Request, call_next):
        request_id = str(uuid4())
        started = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception:
            request.state.error_category = "internal"
            response = JSONResponse(status_code=500, content={"detail": "Hệ thống gặp lỗi xử lý. Vui lòng thử lại sau."})
        response.headers["X-Request-ID"] = request_id
        logging.getLogger("app.api").info(
            "request_id=%s route=%s provider=%s status=%s latency_ms=%.3f error=%s",
            request_id, getattr(request.state, "route_type", None),
            getattr(request.state, "provider", None), response.status_code,
            (time.perf_counter() - started) * 1000,
            getattr(request.state, "error_category", None),
        )
        return response

    if app_settings.cors_origins:
        application.add_middleware(
            CORSMiddleware,
            allow_origins=app_settings.cors_origins,
            allow_credentials=False,
            allow_methods=["GET", "POST"],
            allow_headers=["Content-Type"],
            expose_headers=["X-Request-ID"],
        )

    application.include_router(api_router)
    return application


app = create_app()
