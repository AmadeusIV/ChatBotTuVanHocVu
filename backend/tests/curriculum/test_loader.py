import csv
from pathlib import Path

import pytest

from app.services.curriculum.loader import (
    REQUIRED_COLUMNS,
    CurriculumValidationError,
    load_curriculum_csv,
)


BASE_ROW = {
    "semester": "Học kỳ 3",
    "course_type": "Bắt Buộc",
    "elective_group": "",
    "stt": "1",
    "course_code": "71SEPT30023",
    "course_name": "Kỹ thuật lập trình",
    "credits": "3",
    "theory_hours": "30",
    "practice_hours": "30",
    "prerequisite_courses": "71SEPP10013, 71SEIN10033",
    "prior_courses": "71SEPP10013; 71SEIN10033",
    "notes": "",
}


def _write_csv(
    path: Path,
    rows: list[dict[str, str]],
    *,
    fieldnames: list[str] | None = None,
    encoding: str = "utf-8",
) -> None:
    selected_fields = fieldnames or sorted(REQUIRED_COLUMNS)
    with path.open("w", encoding=encoding, newline="") as target:
        writer = csv.DictWriter(target, fieldnames=selected_fields)
        writer.writeheader()
        writer.writerows(rows)


def _load(path: Path):
    return load_curriculum_csv(
        path,
        program="Kỹ thuật phần mềm",
        cohort="K30",
        source_document_id="vlu-se-k30-curriculum",
    )


def test_valid_csv_loads_typed_course_record_and_preserves_context(
    tmp_path: Path,
) -> None:
    path = tmp_path / "curriculum.csv"
    row = {**BASE_ROW, "elective_group": "TC102", "notes": "Học phần chuyên ngành"}
    _write_csv(path, [row])

    records = _load(path)

    assert len(records) == 1
    assert records[0].course_code == "71SEPT30023"
    assert records[0].semester == "Học kỳ 3"
    assert records[0].elective_group == "TC102"
    assert records[0].program == "Kỹ thuật phần mềm"
    assert records[0].cohort == "K30"
    assert records[0].source_document_id == "vlu-se-k30-curriculum"


@pytest.mark.parametrize("encoding", ["utf-8", "utf-8-sig"])
def test_utf8_and_utf8_bom_preserve_vietnamese(
    tmp_path: Path,
    encoding: str,
) -> None:
    path = tmp_path / f"curriculum-{encoding}.csv"
    _write_csv(path, [BASE_ROW], encoding=encoding)

    assert _load(path)[0].course_name == "Kỹ thuật lập trình"


def test_missing_required_column_is_rejected(tmp_path: Path) -> None:
    path = tmp_path / "curriculum.csv"
    fields = sorted(REQUIRED_COLUMNS - {"course_code"})
    row = {key: value for key, value in BASE_ROW.items() if key in fields}
    _write_csv(path, [row], fieldnames=fields)

    with pytest.raises(CurriculumValidationError, match="course_code"):
        _load(path)


def test_missing_course_code_is_rejected(tmp_path: Path) -> None:
    path = tmp_path / "curriculum.csv"
    _write_csv(path, [{**BASE_ROW, "course_code": ""}])

    with pytest.raises(CurriculumValidationError, match="Missing course_code"):
        _load(path)


def test_duplicate_course_code_is_rejected(tmp_path: Path) -> None:
    path = tmp_path / "curriculum.csv"
    _write_csv(path, [BASE_ROW, {**BASE_ROW, "stt": "2"}])

    with pytest.raises(CurriculumValidationError, match="Duplicate course_code"):
        _load(path)


def test_prerequisite_and_prior_courses_are_parsed(tmp_path: Path) -> None:
    path = tmp_path / "curriculum.csv"
    _write_csv(path, [BASE_ROW])

    record = _load(path)[0]

    assert record.prerequisite_courses == ("71SEPP10013", "71SEIN10033")
    assert record.prior_courses == ("71SEPP10013", "71SEIN10033")


def test_optional_blank_fields_are_none_or_empty_tuple(tmp_path: Path) -> None:
    path = tmp_path / "curriculum.csv"
    row = {
        **BASE_ROW,
        "elective_group": "",
        "theory_hours": "",
        "practice_hours": "",
        "prerequisite_courses": "",
        "prior_courses": "",
        "notes": "",
    }
    _write_csv(path, [row])

    record = _load(path)[0]

    assert record.elective_group is None
    assert record.theory_hours is None
    assert record.practice_hours is None
    assert record.prerequisite_courses == ()
    assert record.prior_courses == ()
    assert record.notes is None


def test_numeric_fields_are_converted_to_integers(tmp_path: Path) -> None:
    path = tmp_path / "curriculum.csv"
    _write_csv(path, [BASE_ROW])

    record = _load(path)[0]

    assert record.sequence_number == 1
    assert record.credits == 3
    assert record.theory_hours == 30
    assert record.practice_hours == 30


def test_invalid_numeric_value_is_rejected(tmp_path: Path) -> None:
    path = tmp_path / "curriculum.csv"
    _write_csv(path, [{**BASE_ROW, "credits": "ba"}])

    with pytest.raises(CurriculumValidationError, match="credits"):
        _load(path)
