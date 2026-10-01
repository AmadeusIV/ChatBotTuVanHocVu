from dataclasses import dataclass

from app.services.advisor.models import EvidenceItem
from app.services.structured.normalization import normalize_lookup_text


STOP_WORDS = {
    "ai", "bao", "biet", "cac", "cho", "co", "cua", "duoc", "gi", "hoc",
    "la", "mot", "nao", "nhu", "nhung", "quy", "sinh", "the", "thi", "toi",
    "trong", "va", "ve",
}
TEMPORAL_OR_PERSONAL_MARKERS = (
    "hom nay", "hien tai", "gan nhat", "nam nay", "hoc ky nay", "cua toi",
    "tai khoan", "chieu mai",
)


@dataclass(frozen=True)
class SufficiencyDecision:
    sufficient: bool
    reason: str


class BaselineEvidenceSufficiencyPolicy:
    """Conservative lexical baseline; it intentionally avoids score calibration."""

    def evaluate(
        self, question: str, evidence: tuple[EvidenceItem, ...]
    ) -> SufficiencyDecision:
        if not evidence:
            return SufficiencyDecision(False, "no_retrieved_evidence")
        normalized_question = normalize_lookup_text(question)
        normalized_context = normalize_lookup_text(
            " ".join(item.content for item in evidence)
        )
        for marker in TEMPORAL_OR_PERSONAL_MARKERS:
            if marker in normalized_question and marker not in normalized_context:
                return SufficiencyDecision(False, f"unsupported_marker:{marker}")
        query_terms = {
            token
            for token in normalized_question.split()
            if len(token) >= 3 and token not in STOP_WORDS
        }
        if not query_terms:
            return SufficiencyDecision(False, "no_informative_query_terms")
        overlap = query_terms.intersection(normalized_context.split())
        minimum_overlap = 1 if len(query_terms) <= 3 else 2
        if len(overlap) < minimum_overlap:
            return SufficiencyDecision(False, "insufficient_lexical_support")
        return SufficiencyDecision(True, "direct_lexical_support")
