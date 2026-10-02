from functools import lru_cache
from pathlib import Path
from typing import Literal

from fastapi import Request
from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Centralized application configuration loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
        hide_input_in_errors=True,
    )

    app_name: str = "VLU Software Engineering Academic Advising Chatbot"
    app_version: str = "0.1.0"
    app_env: Literal["development", "test", "production"] = "development"
    app_host: str = "127.0.0.1"
    app_port: int = Field(default=8000, ge=1, le=65535)
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    cors_origins: list[str] = Field(
        default_factory=lambda: [
            "http://127.0.0.1:5173",
            "http://localhost:5173",
        ]
    )

    ollama_base_url: str = "http://127.0.0.1:11434"
    llm_provider: Literal["ollama", "gemini"] = "ollama"
    llm_model: str = "qwen3:4b"
    gemini_api_key: SecretStr | None = Field(default=None, repr=False, exclude=True)
    gemini_model: str = Field(default="gemini-2.5-flash-lite", min_length=1)
    gemini_timeout_seconds: int = Field(default=60, gt=0)
    gemini_max_retries: int = Field(default=2, ge=0, le=2)
    gemini_retry_base_seconds: float = Field(default=1.0, gt=0, le=10, allow_inf_nan=False)
    gemini_retry_max_delay_seconds: float = Field(default=10.0, gt=0, le=30, allow_inf_nan=False)
    embedding_provider: Literal["ollama"] = "ollama"
    embedding_model: str = "qwen3-embedding:0.6b"

    vector_db: Literal["chroma"] = "chroma"
    chroma_persist_directory: Path = Path("data/vector_store")
    chroma_collection_name: str = "vlu_software_engineering"
    raw_documents_directory: Path = Path("data/raw/software-engineering")
    processed_documents_directory: Path = Path("data/processed")
    evaluation_dataset_path: Path = Path("data/evaluation/retrieval_questions.json")

    institution_name: str = "Van Lang University"
    faculty_name: str = "Faculty of Mechanical, Electrical and Computer Engineering"
    program_name: str = "Software Engineering"
    cohort_name: str = "K30"
    chat_max_message_length: int = Field(default=2000, gt=0, le=10000)
    dataset_manifest_path: Path = Path("data/manifests/software-engineering-k30.json")

    chunk_size: int = Field(default=800, gt=0)
    chunk_overlap: int = Field(default=100, ge=0)
    retrieval_top_k: int = Field(default=5, gt=0)
    retrieval_score_threshold: float | None = Field(default=None, ge=0.0)
    max_context_tokens: int = Field(default=4000, gt=0)

    llm_temperature: float = Field(default=0.0, ge=0.0, le=2.0)
    llm_max_output_tokens: int = Field(default=768, gt=0)
    llm_request_timeout_seconds: int = Field(default=120, gt=0)
    embedding_batch_size: int = Field(default=8, gt=0)
    ollama_request_timeout_seconds: int = Field(default=120, gt=0)

    allowed_document_extensions: list[str] = Field(
        default_factory=lambda: [".pdf", ".docx", ".txt"]
    )
    max_document_size_mb: int = Field(default=25, gt=0)

    @model_validator(mode="after")
    def validate_chunking_settings(self) -> "Settings":
        if self.chunk_overlap >= self.chunk_size:
            raise ValueError("chunk_overlap must be smaller than chunk_size")
        return self


@lru_cache
def load_settings() -> Settings:
    """Load and cache process-wide settings."""
    return Settings()


def get_settings(request: Request) -> Settings:
    """Resolve the settings instance attached to the current FastAPI app."""
    return request.app.state.settings
