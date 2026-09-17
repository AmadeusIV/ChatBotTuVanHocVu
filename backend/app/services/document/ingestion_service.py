import logging
from pathlib import Path

from app.core.config import Settings
from app.services.document.chunker import chunk_document
from app.services.document.cleaner import clean_document
from app.services.document.errors import EmptyDocumentError
from app.services.document.loaders import load_document
from app.services.document.models import IngestionResult


logger = logging.getLogger(__name__)


class DocumentIngestionService:
    """Coordinate validation, extraction, cleaning, and chunking."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def ingest(
        self,
        file_path: Path,
        *,
        source: str | None = None,
        document_id: str | None = None,
    ) -> IngestionResult:
        loaded_document = load_document(
            file_path,
            source=source,
            document_id=document_id,
            allowed_extensions=tuple(self._settings.allowed_document_extensions),
            max_size_bytes=self._settings.max_document_size_mb * 1024 * 1024,
        )
        cleaned_document = clean_document(loaded_document)
        chunks = chunk_document(
            cleaned_document,
            chunk_size=self._settings.chunk_size,
            chunk_overlap=self._settings.chunk_overlap,
        )
        if not chunks:
            raise EmptyDocumentError(
                f"No chunks were created from '{cleaned_document.document_name}'."
            )

        logger.info(
            "Document ingestion completed: document_id=%s file_type=%s chunks=%d",
            cleaned_document.document_id,
            cleaned_document.file_type,
            len(chunks),
        )
        return IngestionResult(document=cleaned_document, chunks=chunks)

