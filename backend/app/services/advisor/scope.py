import re
from dataclasses import dataclass

from app.services.advisor.models import EvidenceItem


COHORT_PATTERN = re.compile(r"(?<![A-Z0-9])K\s*[-:]?\s*(\d{2})(?!\d)", re.IGNORECASE)


@dataclass(frozen=True)
class ScopeDecision:
    allowed: bool
    reason: str


class AcademicScopePolicy:
    """Enforce explicit cohort constraints without narrowing general regulations."""

    def __init__(self, *, supported_cohort: str) -> None:
        self._supported_cohort = _canonical_cohort(supported_cohort)

    def evaluate_curriculum(self, question: str) -> ScopeDecision:
        requested = _requested_cohorts(question)
        if requested and requested != {self._supported_cohort}:
            return ScopeDecision(
                False,
                f"unsupported_curriculum_cohort:{','.join(sorted(requested))}",
            )
        return ScopeDecision(True, "curriculum_scope_supported")

    def evaluate_regulation(
        self, question: str, evidence: tuple[EvidenceItem, ...]
    ) -> ScopeDecision:
        requested = _requested_cohorts(question)
        if not requested or requested == {self._supported_cohort}:
            return ScopeDecision(True, "regulation_scope_supported")
        restricted_cohorts = {
            _canonical_cohort(item.cohort)
            for item in evidence
            if item.cohort and _canonical_cohort(item.cohort)
        }
        if not restricted_cohorts:
            return ScopeDecision(
                True, "general_regulation_without_cohort_restriction"
            )
        if requested == restricted_cohorts:
            return ScopeDecision(True, "regulation_cohort_matches_evidence")
        return ScopeDecision(
            False,
            f"conflicting_regulation_cohort:{','.join(sorted(requested))}",
        )


def _requested_cohorts(question: str) -> set[str]:
    return {f"K{match}" for match in COHORT_PATTERN.findall(question.upper())}


def _canonical_cohort(value: str) -> str:
    match = COHORT_PATTERN.search(value.strip().upper())
    return f"K{match.group(1)}" if match else value.strip().upper()
