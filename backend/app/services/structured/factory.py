from app.services.curriculum.loader import load_curriculum_csv
from app.services.curriculum.service import CurriculumLookupService
from app.services.document.manifest import LoadedDatasetManifest, ManifestDocument
from app.services.grading.loader import load_grade_conversion_csv
from app.services.grading.service import GradeConversionLookupService
from app.services.routing.service import DeterministicQueryRouter
from app.services.structured.query_service import StructuredAcademicQueryService
from app.services.structured.source import source_metadata_from_manifest


def build_structured_query_service(
    loaded_manifest: LoadedDatasetManifest,
) -> StructuredAcademicQueryService:
    """Build the local structured branch from the two manifest-backed CSV files."""
    curriculum_entry = _single_document(loaded_manifest, "curriculum")
    grade_entry = _single_document(loaded_manifest, "grade_conversion_table")
    program = curriculum_entry.applicability.program
    cohort = curriculum_entry.applicability.cohort
    if not program or not cohort:
        raise ValueError("Curriculum manifest entry requires program and cohort")

    curriculum_records = load_curriculum_csv(
        loaded_manifest.resolve_document_path(curriculum_entry),
        program=program,
        cohort=cohort,
        source_document_id=curriculum_entry.document_id,
    )
    grade_records = load_grade_conversion_csv(
        loaded_manifest.resolve_document_path(grade_entry),
        source_document_id=grade_entry.document_id,
    )
    curriculum_service = CurriculumLookupService(
        curriculum_records,
        source=source_metadata_from_manifest(curriculum_entry),
    )
    grading_service = GradeConversionLookupService(
        grade_records,
        source=source_metadata_from_manifest(grade_entry),
    )
    router = DeterministicQueryRouter(course_names=curriculum_service.course_names)
    return StructuredAcademicQueryService(
        router=router,
        curriculum=curriculum_service,
        grading=grading_service,
    )


def _single_document(
    loaded_manifest: LoadedDatasetManifest,
    document_type: str,
) -> ManifestDocument:
    matches = [
        entry
        for entry in loaded_manifest.manifest.documents
        if entry.document_type == document_type
    ]
    if len(matches) != 1:
        raise ValueError(
            f"Expected exactly one '{document_type}' manifest entry, got {len(matches)}"
        )
    return matches[0]
