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


@pytest.mark.parametrize("query,expected", [
    ("Điểm 5.0 đổi sang thang 4 như thế nào?", QueryRoute.STRUCTURED_GRADING),
    ("Nếu được 10 điểm thì điểm chữ và điểm hệ 4 là gì?", QueryRoute.STRUCTURED_GRADING),
    ("Cho mình hỏi muốn tốt nghiệp thì cần đáp ứng những điều kiện nào?", QueryRoute.RAG_REGULATION),
    ("Chuẩn ngoại ngữ khi tốt nghiệp được quy định như thế nào?", QueryRoute.RAG_REGULATION),
    ("Sinh viên cần đạt trình độ tiếng Anh nào để tốt nghiệp?", QueryRoute.RAG_REGULATION),
    ("Quy định về điểm trung bình tích lũy được nêu như thế nào?", QueryRoute.RAG_REGULATION),
])
def test_phase7_reproduced_student_paraphrases(query, expected):
    assert DeterministicQueryRouter().route(query).route == expected


def test_phase7_integer_score_and_absent_exact_score():
    service = build_structured_query_service(load_dataset_manifest(MANIFEST_PATH))
    result = service.query("Nếu được 10 điểm thì điểm chữ và điểm hệ 4 là gì?")
    assert result.data is not None
    assert result.data["ten_point_score"] == "10.0"
    assert result.data["letter_grade"] == "A+"
    assert service.query("Điểm 8.55 được quy đổi như thế nào?").data is None


@pytest.mark.parametrize("query", [
    "GPA hiện tại của tài khoản sinh viên tôi là bao nhiêu?",
    "Điểm tích lũy hiện tại của tôi là bao nhiêu?",
    "Tôi muốn học tiếng Anh, nên bắt đầu thế nào?",
    "Dựa vào điểm hiện tại của tôi, hãy chọn giúp tôi các môn nên đăng ký kỳ tới.",
])
def test_phase7_routing_does_not_expand_into_personal_or_general_language_advice(query):
    assert DeterministicQueryRouter().route(query).route == QueryRoute.UNKNOWN
