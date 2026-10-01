from app.services.document.manifest import ManifestDocument
from app.services.structured.models import StructuredSourceMetadata


def source_metadata_from_manifest(
    entry: ManifestDocument,
) -> StructuredSourceMetadata:
    """Map only source fields actually present in the dataset manifest."""
    return StructuredSourceMetadata(
        document_id=entry.document_id,
        title=entry.title,
        source_url=entry.provenance.source_url,
        program=entry.applicability.program,
        cohort=entry.applicability.cohort,
        version=entry.version,
        provenance_type=entry.provenance.provenance_type,
    )
