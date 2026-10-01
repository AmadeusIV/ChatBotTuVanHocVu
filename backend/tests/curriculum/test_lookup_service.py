from pathlib import Path

from app.services.curriculum.loader import load_curriculum_csv
from app.services.curriculum.service import CurriculumLookupService
from app.services.document.manifest import load_dataset_manifest
from app.services.structured.source import source_metadata_from_manifest


MANIFEST_PATH = Path("data/manifests/software-engineering-k30.json")


def _service() -> CurriculumLookupService:
    manifest = load_dataset_manifest(MANIFEST_PATH)
    entry = manifest.document("vlu-se-k30-curriculum")
    records = load_curriculum_csv(
        manifest.resolve_document_path(entry),
        program=entry.applicability.program or "",
        cohort=entry.applicability.cohort or "",
        source_document_id=entry.document_id,
    )
    return CurriculumLookupService(
        records,
        source=source_metadata_from_manifest(entry),
    )


def test_exact_course_code_returns_semester_credits_and_source() -> None:
    result = _service().find_by_code("71sede40064")

    assert result is not None
    assert result.course.course_name == "Kiến trúc và thiết kế phần mềm"
    assert result.course.semester == "Học kỳ 6"
    assert result.course.credits == 4
    assert result.course.course_type == "Bắt Buộc"
    assert result.source.document_id == "vlu-se-k30-curriculum"
    assert result.source.program == "Kỹ thuật phần mềm"
    assert result.source.cohort == "K30"
    assert result.source.version == "K30"


def test_course_name_lookup_is_case_and_accent_insensitive() -> None:
    result = _service().find_by_name("KIEN TRUC VA THIET KE PHAN MEM")

    assert result is not None
    assert result.course.course_code == "71SEDE40064"


def test_prerequisite_and_prior_course_lookups_preserve_exact_codes() -> None:
    prerequisite = _service().find_by_code("71ENG210023")
    prior = _service().find_by_name("Kiến trúc và thiết kế phần mềm")

    assert prerequisite is not None
    assert prerequisite.course.prerequisite_courses == ("71ENG110013",)
    assert prior is not None
    assert prior.course.prior_courses == ("71SERE40033", "71SESA30094")


def test_elective_course_preserves_group_and_type() -> None:
    result = _service().find_by_name("Cầu lông")

    assert result is not None
    assert result.course.course_type == "Tự Chọn"
    assert result.course.elective_group == "TC102 (Chọn 2 / 28 tín chỉ)"


def test_find_in_query_uses_code_or_longest_known_name() -> None:
    by_code = _service().find_in_query("71SEDE40064 học kỳ nào?")
    by_name = _service().find_in_query(
        "Môn kiến trúc và thiết kế phần mềm học trước môn nào?"
    )

    assert by_code is not None
    assert by_name is not None
    assert by_code.course.course_code == "71SEDE40064"
    assert by_name.course.course_code == "71SEDE40064"


def test_unknown_course_returns_none() -> None:
    service = _service()

    assert service.find_by_code("71UNKNOWN") is None
    assert service.find_by_name("Môn không tồn tại") is None
