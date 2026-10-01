import csv
from decimal import Decimal, InvalidOperation
from pathlib import Path

from pydantic import ValidationError

from app.services.grading.models import GradeConversionRecord


REQUIRED_COLUMNS = {"TT", "Diem_chu", "Thang_diem_10", "Thang_diem_4"}


class GradeConversionValidationError(ValueError):
    """Raised when the structured grade conversion table is invalid."""


def load_grade_conversion_csv(
    path: Path,
    *,
    source_document_id: str,
) -> tuple[GradeConversionRecord, ...]:
    """Load exact grade conversions without interpolating missing scores."""
    resolved_path = path.resolve()
    if not resolved_path.is_file():
        raise GradeConversionValidationError(
            f"Grade conversion CSV does not exist: {path}"
        )
    try:
        with resolved_path.open("r", encoding="utf-8-sig", newline="") as source_file:
            reader = csv.DictReader(source_file)
            columns = set(reader.fieldnames or ())
            missing = sorted(REQUIRED_COLUMNS - columns)
            if missing:
                raise GradeConversionValidationError(
                    "Grade conversion CSV is missing required columns: "
                    + ", ".join(missing)
                )
            rows = list(reader)
    except UnicodeDecodeError as exc:
        raise GradeConversionValidationError(
            f"Grade conversion CSV must use UTF-8 encoding: {path}"
        ) from exc

    records: list[GradeConversionRecord] = []
    seen_sequence_numbers: set[int] = set()
    seen_scores: set[Decimal] = set()
    for row_number, row in enumerate(rows, start=2):
        try:
            sequence_number = int((row.get("TT") or "").strip())
            ten_point_score = _parse_decimal(row.get("Thang_diem_10"), "Thang_diem_10")
            four_point_score = _parse_decimal(row.get("Thang_diem_4"), "Thang_diem_4")
            record = GradeConversionRecord(
                sequence_number=sequence_number,
                letter_grade=(row.get("Diem_chu") or "").strip(),
                ten_point_score=ten_point_score,
                four_point_score=four_point_score,
                source_document_id=source_document_id,
            )
        except (ValueError, ValidationError) as exc:
            raise GradeConversionValidationError(
                f"Invalid grade conversion data at CSV row {row_number}: {exc}"
            ) from exc
        if sequence_number in seen_sequence_numbers:
            raise GradeConversionValidationError(
                f"Duplicate TT '{sequence_number}' at CSV row {row_number}"
            )
        if ten_point_score in seen_scores:
            raise GradeConversionValidationError(
                f"Duplicate Thang_diem_10 '{ten_point_score}' at CSV row {row_number}"
            )
        seen_sequence_numbers.add(sequence_number)
        seen_scores.add(ten_point_score)
        records.append(record)

    if not records:
        raise GradeConversionValidationError("Grade conversion CSV must not be empty")
    return tuple(records)


def _parse_decimal(value: str | None, field: str) -> Decimal:
    normalized = (value or "").strip().replace(",", ".")
    if not normalized:
        raise ValueError(f"Missing {field}")
    try:
        return Decimal(normalized)
    except InvalidOperation as exc:
        raise ValueError(f"Invalid decimal for {field}: {value!r}") from exc
