import re
from collections.abc import Iterable

from app.services.routing.models import QueryRoute, RoutingResult
from app.services.structured.normalization import normalize_lookup_text


COURSE_CODE_PATTERN = re.compile(r"\b\d{2}[a-z]{2,6}\d{4,6}\b", re.IGNORECASE)

GRADE_CONVERSION_PHRASES = (
    "quy doi",
    "doi ra gpa",
    "bang quy doi diem",
    "thang 10 sang thang 4",
    "thang diem 10 sang thang diem 4",
    "sang gpa",
    "doi sang thang 4",
)
GRADE_LETTER_PHRASES = (
    "diem chu gi",
    "ra diem chu",
    "thuoc diem chu",
    "tra cuu diem chu",
    "diem chu ung voi",
    "diem chu tu bao nhieu",
    "tuong ung diem chu",
)
CURRICULUM_INTENTS = (
    "hoc ky nao",
    "bao nhieu tin chi",
    "mon tien quyet",
    "hoc phan tien quyet",
    "hoc truoc mon nao",
    "mon hoc truoc",
    "thuoc nhom tu chon",
    "loai hoc phan",
    "ma mon",
    "ma hoc phan",
)
CURRICULUM_SCOPE_PHRASES = (
    "chuong trinh dao tao",
    "lo trinh hoc",
    "danh sach mon",
)
REGULATION_PHRASES = (
    "dieu kien tot nghiep",
    "cong nhan tot nghiep",
    "du dieu kien tot nghiep",
    "xet tot nghiep",
    "nhan bang tot nghiep",
    "canh bao hoc tap",
    "buoc thoi hoc",
    "dang ky hoc phan",
    "dang ky toi thieu",
    "dang ky toi da",
    "rut hoc phan",
    "hoc lai",
    "thi lai",
    "hoc cai thien",
    "thoi gian dao tao",
    "nghi hoc tam thoi",
    "bao luu",
    "chuyen doi tin chi",
    "quy che",
    "quy dinh hoc vu",
    "giao duc quoc phong",
    "giao duc the chat",
    "xep loai hoc luc",
    "cach tinh gpa",
    "gpa tich luy",
    "gdqp",
    "gdqp an",
    "quoc phong an ninh",
)
PASSING_GRADE_PHRASES = (
    "qua mon",
    "dat hoc phan",
    "dat mon",
    "diem dat toi thieu",
    "diem hoc phan toi thieu",
)
CREDIT_POLICY_PHRASES = (
    "mot tin chi",
    "tin chi tuong duong",
    "cap bang cu nhan",
    "khoi luong hoc tap",
    "hoc ky thong thuong",
)
GRADUATION_CLASSIFICATION_PHRASES = (
    "hang tot nghiep",
    "xep hang tot nghiep",
    "xep loai tot nghiep",
    "giam mot muc",
)


class DeterministicQueryRouter:
    """Route Vietnamese academic queries using explicit inspectable rules."""

    def __init__(self, *, course_names: Iterable[str] = ()) -> None:
        self._normalized_course_names = tuple(
            sorted(
                {
                    normalize_lookup_text(course_name)
                    for course_name in course_names
                    if course_name.strip()
                },
                key=len,
                reverse=True,
            )
        )

    def route(self, query: str) -> RoutingResult:
        normalized_query = normalize_lookup_text(query)
        if not normalized_query:
            return self._result(
                QueryRoute.UNKNOWN,
                "blank_query",
                normalized_query,
            )
        if self._is_grading_query(normalized_query):
            return self._result(
                QueryRoute.STRUCTURED_GRADING,
                "grade_conversion_or_letter_rule",
                normalized_query,
            )
        if COURSE_CODE_PATTERN.search(query) or self._contains_known_course(
            normalized_query
        ):
            return self._result(
                QueryRoute.STRUCTURED_CURRICULUM,
                "known_course_code_or_name_rule",
                normalized_query,
            )
        if self._is_academic_term_definition(normalized_query):
            return self._result(
                QueryRoute.RAG_REGULATION,
                "academic_term_definition_rule",
                normalized_query,
            )
        if self._is_curriculum_query(normalized_query):
            return self._result(
                QueryRoute.STRUCTURED_CURRICULUM,
                "curriculum_intent_rule",
                normalized_query,
            )
        if self._is_regulation_paraphrase(normalized_query):
            return self._result(
                QueryRoute.RAG_REGULATION,
                "graduation_or_gpa_policy_concepts_rule",
                normalized_query,
            )
        if any(
            phrase in normalized_query
            for phrase in (
                *REGULATION_PHRASES,
                *PASSING_GRADE_PHRASES,
                *CREDIT_POLICY_PHRASES,
                *GRADUATION_CLASSIFICATION_PHRASES,
            )
        ):
            return self._result(
                QueryRoute.RAG_REGULATION,
                "academic_regulation_rule",
                normalized_query,
            )
        return self._result(QueryRoute.UNKNOWN, "no_supported_rule", normalized_query)

    @staticmethod
    def _is_grading_query(normalized_query: str) -> bool:
        phrase_match = any(
            phrase in normalized_query
            for phrase in (*GRADE_CONVERSION_PHRASES, *GRADE_LETTER_PHRASES)
        )
        letter_grade_range = (
            "diem chu" in normalized_query and "tu bao nhieu" in normalized_query
        )
        letter_and_scale = "diem chu" in normalized_query and any(
            scale in normalized_query for scale in ("diem he 4", "thang 4")
        )
        return phrase_match or letter_grade_range or letter_and_scale

    @staticmethod
    def _is_regulation_paraphrase(normalized_query: str) -> bool:
        graduation_requirements = "tot nghiep" in normalized_query and any(
            concept in normalized_query for concept in ("dieu kien", "ngoai ngu", "tieng anh")
        )
        cumulative_grade_policy = (
            "quy dinh" in normalized_query and "diem trung binh tich luy" in normalized_query
        )
        return graduation_requirements or cumulative_grade_policy

    @staticmethod
    def _is_curriculum_query(normalized_query: str) -> bool:
        scoped_intent = (
            ("mon " in f"{normalized_query} " or "hoc phan" in normalized_query)
            and any(intent in normalized_query for intent in CURRICULUM_INTENTS)
        )
        return scoped_intent or any(
            phrase in normalized_query for phrase in CURRICULUM_SCOPE_PHRASES
        )

    @staticmethod
    def _is_academic_term_definition(normalized_query: str) -> bool:
        terms = tuple(
            term
            for term in ("tien quyet", "hoc truoc", "song hanh")
            if term in normalized_query
        )
        asks_definition = any(
            phrase in normalized_query
            for phrase in ("dinh nghia", "la gi", "khac nhau", "phan biet")
        )
        compares_terms = len(terms) >= 2 and "khac" in normalized_query
        return bool(terms) and (asks_definition or compares_terms)

    def _contains_known_course(self, normalized_query: str) -> bool:
        padded_query = f" {normalized_query} "
        return any(
            f" {course_name} " in padded_query
            for course_name in self._normalized_course_names
        )

    @staticmethod
    def _result(
        route: QueryRoute,
        reason: str,
        normalized_query: str,
    ) -> RoutingResult:
        return RoutingResult(
            route=route,
            reason=reason,
            normalized_query=normalized_query,
        )
