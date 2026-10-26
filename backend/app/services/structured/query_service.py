import re
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict

from app.services.curriculum.service import CurriculumLookupService
from app.services.grading.service import GradeConversionLookupService
from app.services.routing.models import QueryRoute
from app.services.routing.service import DeterministicQueryRouter
from app.services.structured.models import StructuredSourceMetadata
from app.services.structured.normalization import normalize_lookup_text


DECIMAL_SCORE_PATTERN = re.compile(r"(?<!\d)(10[.,]0|[0-9][.,][0-9])(?!\d)")
INTEGER_SCORE_PATTERN = re.compile(
    r"(?<!\d)(10|[0-9])(?=\s*(?:diem|quy\s*doi))(?!\d)",
    re.IGNORECASE,
)
LETTER_GRADE_PATTERN = re.compile(
    r"(?<![A-Z0-9])(A\+|B\+|A|B|C\+|C|D|F)(?![A-Z0-9])",
    re.IGNORECASE,
)


class StructuredQueryResult(BaseModel):
    """Machine-readable routing and optional structured lookup output."""

    model_config = ConfigDict(frozen=True)

    route: QueryRoute
    reason: str
    normalized_query: str
    data: dict[str, Any] | None = None
    sources: tuple[StructuredSourceMetadata, ...] = ()


class StructuredAcademicQueryService:
    """Route a query and execute only deterministic structured branches."""

    def __init__(
        self,
        *,
        router: DeterministicQueryRouter,
        curriculum: CurriculumLookupService,
        grading: GradeConversionLookupService,
    ) -> None:
        self._router = router
        self._curriculum = curriculum
        self._grading = grading

    def query(self, query: str) -> StructuredQueryResult:
        routing = self._router.route(query)
        if routing.route == QueryRoute.STRUCTURED_CURRICULUM:
            lookup = self._curriculum.find_in_query(query)
            return StructuredQueryResult(
                **routing.model_dump(),
                data=lookup.course.model_dump(mode="json") if lookup else None,
                sources=(lookup.source,) if lookup else (),
            )
        if routing.route == QueryRoute.STRUCTURED_GRADING:
            score = _extract_score(query)
            if score is not None:
                lookup = self._grading.find_by_score(score)
                return StructuredQueryResult(
                    **routing.model_dump(),
                    data=(
                        lookup.conversion.model_dump(mode="json") if lookup else None
                    ),
                    sources=(lookup.source,) if lookup else (),
                )
            letter = _extract_letter_grade(query, routing.normalized_query)
            lookup = self._grading.find_by_letter(letter) if letter else None
            if lookup is not None:
                return StructuredQueryResult(
                    **routing.model_dump(),
                    data={
                        "letter_grade": lookup.letter_grade,
                        "conversions": [
                            item.model_dump(mode="json")
                            for item in lookup.conversions
                        ],
                    },
                    sources=(lookup.source,),
                )
            if "bang quy doi" in routing.normalized_query:
                scale = self._grading.get_scale()
                return StructuredQueryResult(
                    **routing.model_dump(),
                    data={
                        "bands": [
                            band.model_dump(mode="json") for band in scale.bands
                        ]
                    },
                    sources=(scale.source,),
                )
            return StructuredQueryResult(
                **routing.model_dump(),
            )
        return StructuredQueryResult(**routing.model_dump())


def _extract_score(query: str) -> Decimal | None:
    match = DECIMAL_SCORE_PATTERN.search(query) or INTEGER_SCORE_PATTERN.search(
        normalize_lookup_text(query)
    )
    if match is None:
        return None
    return Decimal(match.group(1).replace(",", "."))


def _extract_letter_grade(query: str, normalized_query: str) -> str | None:
    if "diem chu" not in normalized_query:
        return None
    match = LETTER_GRADE_PATTERN.search(query.upper())
    return match.group(1).upper() if match else None
