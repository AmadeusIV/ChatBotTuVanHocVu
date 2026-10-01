from pathlib import Path

import pytest

from app.services.document.manifest import load_dataset_manifest
from app.services.routing.models import QueryRoute
from app.services.routing.service import DeterministicQueryRouter
from app.services.structured.factory import build_structured_query_service


MANIFEST_PATH = Path("data/manifests/software-engineering-k30.json")
COURSE_NAMES = (
    "Kiến trúc và thiết kế phần mềm",
    "Kỹ thuật lập trình",
    "Cầu lông",
)


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("71SEDE40064 học ở học kỳ nào?", QueryRoute.STRUCTURED_CURRICULUM),
        (
            "Môn Kiến trúc và thiết kế phần mềm học trước môn nào?",
            QueryRoute.STRUCTURED_CURRICULUM,
        ),
        ("8.5 quy đổi sang thang 4 là bao nhiêu?", QueryRoute.STRUCTURED_GRADING),
        ("Điểm 7,0 ra điểm chữ gì?", QueryRoute.STRUCTURED_GRADING),
        ("Điểm chữ B+ từ bao nhiêu?", QueryRoute.STRUCTURED_GRADING),
        ("Điều kiện công nhận tốt nghiệp là gì?", QueryRoute.RAG_REGULATION),
        ("Khi nào sinh viên bị cảnh báo học tập?", QueryRoute.RAG_REGULATION),
        ("Thời tiết hôm nay thế nào?", QueryRoute.UNKNOWN),
        ("Điểm của môn này sao?", QueryRoute.UNKNOWN),
    ],
)
def test_router_selects_explainable_route(query: str, expected: QueryRoute) -> None:
    result = DeterministicQueryRouter(course_names=COURSE_NAMES).route(query)

    assert result.route == expected
    assert result.reason
    assert result.normalized_query
    assert not hasattr(result, "confidence")


def test_blank_query_is_unknown() -> None:
    result = DeterministicQueryRouter().route("   ")

    assert result.route == QueryRoute.UNKNOWN
    assert result.reason == "blank_query"


@pytest.mark.parametrize(
    "query",
    [
        "Trường hợp nào khiến hạng tốt nghiệp Xuất sắc hoặc Giỏi bị giảm một mức?",
        "Điểm học phần tối thiểu theo thang 10 để qua môn là bao nhiêu?",
        "Một tín chỉ tương đương bao nhiêu giờ học tập định mức?",
        "Chương trình cấp bằng cử nhân yêu cầu tối thiểu bao nhiêu tín chỉ?",
        "Khối lượng học tập tối thiểu trong một học kỳ thông thường là bao nhiêu?",
        "Học phần học trước khác học phần tiên quyết ở điểm nào?",
        "Lịch học GDQP-AN cụ thể trong học kỳ hiện tại là ngày nào?",
    ],
)
def test_phase45_regulation_paraphrases_route_to_rag(query: str) -> None:
    result = DeterministicQueryRouter(course_names=COURSE_NAMES).route(query)

    assert result.route == QueryRoute.RAG_REGULATION


def test_structured_query_service_returns_data_and_sources_without_prose() -> None:
    service = build_structured_query_service(load_dataset_manifest(MANIFEST_PATH))

    curriculum = service.query("71SEDE40064 học ở học kỳ nào?")
    grading = service.query("8.5 quy đổi sang thang 4 là bao nhiêu?")
    regulation = service.query("Điều kiện công nhận tốt nghiệp là gì?")

    assert curriculum.route == QueryRoute.STRUCTURED_CURRICULUM
    assert curriculum.data is not None
    assert curriculum.data["semester"] == "Học kỳ 6"
    assert curriculum.sources[0].document_id == "vlu-se-k30-curriculum"
    assert grading.route == QueryRoute.STRUCTURED_GRADING
    assert grading.data is not None
    assert grading.data["four_point_score"] == "3.40"
    assert grading.sources[0].document_id == "vlu-grade-conversion-table"
    assert regulation.route == QueryRoute.RAG_REGULATION
    assert regulation.data is None
    assert regulation.sources == ()


def test_unknown_structured_record_does_not_fabricate_data() -> None:
    service = build_structured_query_service(load_dataset_manifest(MANIFEST_PATH))

    result = service.query("Môn Không tồn tại có bao nhiêu tín chỉ?")

    assert result.route == QueryRoute.STRUCTURED_CURRICULUM
    assert result.data is None
    assert result.sources == ()


def test_grade_scale_query_returns_only_csv_derived_bands() -> None:
    service = build_structured_query_service(load_dataset_manifest(MANIFEST_PATH))

    result = service.query("Cho mình xem bảng quy đổi điểm thang 10 sang thang 4.")

    assert result.route == QueryRoute.STRUCTURED_GRADING
    assert result.data is not None
    assert len(result.data["bands"]) == 8
    assert result.data["bands"][0]["letter_grade"] == "A+"
    assert result.sources[0].provenance_type == "unverified"
