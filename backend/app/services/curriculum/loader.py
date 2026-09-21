import csv
import re
from pathlib import Path

from pydantic import ValidationError

from app.services.curriculum.models import CourseRecord


REQUIRED_COLUMNS = {
    "semester",
    "course_type",
    "elective_group",
    "stt",
    "course_code",
    "course_name",
    "credits",
    "theory_hours",
    "practice_hours",
    "prerequisite_courses",
    "prior_courses",
    "notes",
}
COURSE_LIST_SEPARATOR = re.compile(r"[,;]")


class CurriculumValidationError(ValueError):
    """Raised when structured curriculum data is invalid."""


def load_curriculum_csv(
    path: Path,
    *,
    program: str,
    cohort: str,
    source_document_id: str,
) -> tuple[CourseRecord, ...]:
    """Load UTF-8 curriculum CSV into validated structured course records."""
    resolved_path = path.resolve()
    if not resolved_path.is_file():
        raise CurriculumValidationError(f"Curriculum CSV does not exist: {path}")

    try:
        with resolved_path.open("r", encoding="utf-8-sig", newline="") as source_file:
            reader = csv.DictReader(source_file)
            columns = set(reader.fieldnames or ())
            missing_columns = sorted(REQUIRED_COLUMNS - columns)
            if missing_columns:
                raise CurriculumValidationError(
                    "Curriculum CSV is missing required columns: "
                    + ", ".join(missing_columns)
                )
            rows = list(reader)
    except UnicodeDecodeError as exc:
        raise CurriculumValidationError(
            f"Curriculum CSV must use UTF-8 encoding: {path}"
        ) from exc

    records: list[CourseRecord] = []
    seen_course_codes: set[str] = set()
    for row_number, row in enumerate(rows, start=2):
        course_code = (row.get("course_code") or "").strip()
        if not course_code:
            raise CurriculumValidationError(
                f"Missing course_code at CSV row {row_number}"
            )
        normalized_code = course_code.casefold()
        if normalized_code in seen_course_codes:
            raise CurriculumValidationError(
                f"Duplicate course_code '{course_code}' at CSV row {row_number}"
            )
        seen_course_codes.add(normalized_code)

        try:
            records.append(
                CourseRecord(
                    sequence_number=_parse_required_integer(row, "stt", row_number),
                    course_code=course_code,
                    course_name=(row.get("course_name") or "").strip(),
                    semester=(row.get("semester") or "").strip(),
                    course_type=(row.get("course_type") or "").strip(),
                    elective_group=_optional_text(row.get("elective_group")),
                    credits=_parse_required_integer(row, "credits", row_number),
                    theory_hours=_parse_optional_integer(
                        row, "theory_hours", row_number
                    ),
                    practice_hours=_parse_optional_integer(
                        row, "practice_hours", row_number
                    ),
                    prerequisite_courses=_parse_course_list(
                        row.get("prerequisite_courses")
                    ),
                    prior_courses=_parse_course_list(row.get("prior_courses")),
                    notes=_optional_text(row.get("notes")),
                    program=program,
                    cohort=cohort,
                    source_document_id=source_document_id,
                )
            )
        except ValidationError as exc:
            raise CurriculumValidationError(
                f"Invalid curriculum data at CSV row {row_number}: {exc}"
            ) from exc

    return tuple(records)


def _optional_text(value: str | None) -> str | None:
    stripped = (value or "").strip()
    return stripped or None


def _parse_required_integer(
    row: dict[str, str | None],
    field: str,
    row_number: int,
) -> int:
    raw_value = (row.get(field) or "").strip()
    if not raw_value:
        raise CurriculumValidationError(
            f"Missing {field} at CSV row {row_number}"
        )
    return _parse_integer(raw_value, field, row_number)


def _parse_optional_integer(
    row: dict[str, str | None],
    field: str,
    row_number: int,
) -> int | None:
    raw_value = (row.get(field) or "").strip()
    return _parse_integer(raw_value, field, row_number) if raw_value else None


def _parse_integer(value: str, field: str, row_number: int) -> int:
    try:
        return int(value)
    except ValueError as exc:
        raise CurriculumValidationError(
            f"Invalid integer for {field} at CSV row {row_number}: {value!r}"
        ) from exc


def _parse_course_list(value: str | None) -> tuple[str, ...]:
    if not value or not value.strip():
        return ()
    courses = [item.strip() for item in COURSE_LIST_SEPARATOR.split(value)]
    return tuple(dict.fromkeys(item for item in courses if item))
