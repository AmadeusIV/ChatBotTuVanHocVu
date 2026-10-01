import csv
from decimal import Decimal
from pathlib import Path

import pytest

from app.services.document.manifest import load_dataset_manifest
from app.services.grading.loader import (
    GradeConversionValidationError,
    load_grade_conversion_csv,
)
from app.services.grading.service import GradeConversionLookupService
from app.services.structured.source import source_metadata_from_manifest


MANIFEST_PATH = Path("data/manifests/software-engineering-k30.json")


def _service() -> GradeConversionLookupService:
    manifest = load_dataset_manifest(MANIFEST_PATH)
    entry = manifest.document("vlu-grade-conversion-table")
    records = load_grade_conversion_csv(
        manifest.resolve_document_path(entry),
        source_document_id=entry.document_id,
    )
    return GradeConversionLookupService(
        records,
        source=source_metadata_from_manifest(entry),
    )


def test_numeric_score_lookup_uses_exact_csv_value() -> None:
    result = _service().find_by_score("8,5")

    assert result is not None
    assert result.conversion.ten_point_score == Decimal("8.5")
    assert result.conversion.four_point_score == Decimal("3.40")
    assert result.conversion.letter_grade == "A"
    assert result.source.document_id == "vlu-grade-conversion-table"
    assert result.source.source_url is None
    assert result.source.provenance_type == "unverified"


def test_grade_letter_lookup_returns_only_rows_present_in_table() -> None:
    result = _service().find_by_letter("a+")

    assert result is not None
    assert result.letter_grade == "A+"
    assert len(result.conversions) == 11
    assert result.conversions[0].ten_point_score == Decimal("10.0")
    assert result.conversions[-1].ten_point_score == Decimal("9.0")


def test_unlisted_numeric_score_is_not_interpolated() -> None:
    assert _service().find_by_score("8.55") is None


def test_unknown_letter_returns_none() -> None:
    assert _service().find_by_letter("E") is None


def test_grading_scale_is_derived_from_present_rows() -> None:
    scale = _service().get_scale()

    assert [band.letter_grade for band in scale.bands] == [
        "A+",
        "A",
        "B+",
        "B",
        "C+",
        "C",
        "D",
        "F",
    ]
    assert scale.bands[0].ten_point_min == Decimal("9.0")
    assert scale.bands[0].ten_point_max == Decimal("10.0")
    assert scale.bands[0].record_count == 11


def test_missing_grade_column_is_rejected(tmp_path: Path) -> None:
    path = tmp_path / "grades.csv"
    with path.open("w", encoding="utf-8", newline="") as target:
        writer = csv.DictWriter(
            target,
            fieldnames=["TT", "Diem_chu", "Thang_diem_10"],
        )
        writer.writeheader()

    with pytest.raises(GradeConversionValidationError, match="Thang_diem_4"):
        load_grade_conversion_csv(path, source_document_id="grades")
