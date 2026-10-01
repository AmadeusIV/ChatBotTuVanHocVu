from collections.abc import Sequence

from pydantic import BaseModel, ConfigDict

from app.services.curriculum.models import CourseRecord
from app.services.structured.models import StructuredSourceMetadata
from app.services.structured.normalization import normalize_lookup_text


class AmbiguousCourseError(ValueError):
    """Raised when an exact normalized name maps to multiple courses."""


class CurriculumLookupResult(BaseModel):
    """One exact course record plus citation-ready source metadata."""

    model_config = ConfigDict(frozen=True)

    course: CourseRecord
    source: StructuredSourceMetadata


class CurriculumLookupService:
    """Deterministic exact lookup over validated curriculum records."""

    def __init__(
        self,
        records: Sequence[CourseRecord],
        *,
        source: StructuredSourceMetadata,
    ) -> None:
        if not records:
            raise ValueError("At least one curriculum record is required")
        if any(record.source_document_id != source.document_id for record in records):
            raise ValueError("Curriculum records and source metadata do not match")
        self._source = source
        self._records = tuple(records)
        self._by_code = {
            normalize_lookup_text(record.course_code): record for record in records
        }
        self._by_name: dict[str, list[CourseRecord]] = {}
        for record in records:
            normalized_name = normalize_lookup_text(record.course_name)
            self._by_name.setdefault(normalized_name, []).append(record)

    @property
    def course_names(self) -> tuple[str, ...]:
        return tuple(record.course_name for record in self._records)

    def find_by_code(self, course_code: str) -> CurriculumLookupResult | None:
        record = self._by_code.get(normalize_lookup_text(course_code))
        return self._result(record)

    def find_by_name(self, course_name: str) -> CurriculumLookupResult | None:
        matches = self._by_name.get(normalize_lookup_text(course_name), [])
        if len(matches) > 1:
            raise AmbiguousCourseError(
                f"Multiple courses have normalized name '{course_name}'"
            )
        return self._result(matches[0] if matches else None)

    def find_in_query(self, query: str) -> CurriculumLookupResult | None:
        """Find a code or the longest complete normalized course name in a query."""
        normalized_query = normalize_lookup_text(query)
        for code, record in self._by_code.items():
            if re_contains_token_sequence(normalized_query, code):
                return self._result(record)
        candidates = [
            (normalized_name, records[0])
            for normalized_name, records in self._by_name.items()
            if len(records) == 1
            and re_contains_token_sequence(normalized_query, normalized_name)
        ]
        if not candidates:
            return None
        _, record = max(candidates, key=lambda item: len(item[0]))
        return self._result(record)

    def _result(self, record: CourseRecord | None) -> CurriculumLookupResult | None:
        if record is None:
            return None
        return CurriculumLookupResult(course=record, source=self._source)


def re_contains_token_sequence(text: str, candidate: str) -> bool:
    """Match a normalized phrase without allowing partial alphanumeric tokens."""
    padded_text = f" {text} "
    return f" {candidate} " in padded_text
