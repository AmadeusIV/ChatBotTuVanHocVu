from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


FileType = Literal["pdf", "docx", "txt"]


class DocumentMetadata(BaseModel):
    """Source metadata shared by extracted sections and chunks."""

    model_config = ConfigDict(frozen=True)

    document_id: str
    document_name: str
    source: str | None = None
    file_type: FileType
    page_number: int | None = Field(default=None, ge=1)
    section: str | None = None


class DocumentSection(BaseModel):
    """A logical unit extracted from a source document."""

    model_config = ConfigDict(frozen=True)

    text: str
    metadata: DocumentMetadata


class LoadedDocument(BaseModel):
    """A parsed document before or after cleaning."""

    model_config = ConfigDict(frozen=True)

    document_id: str
    document_name: str
    source: str | None = None
    file_type: FileType
    sections: tuple[DocumentSection, ...]


class DocumentChunk(BaseModel):
    """A clean text chunk ready to be passed to an embedding provider."""

    model_config = ConfigDict(frozen=True)

    chunk_id: str
    chunk_index: int = Field(ge=0)
    text: str
    metadata: DocumentMetadata


class IngestionResult(BaseModel):
    """Output of the Phase 2 document ingestion pipeline."""

    model_config = ConfigDict(frozen=True)

    document: LoadedDocument
    chunks: tuple[DocumentChunk, ...]

