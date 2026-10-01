from app.core.config import Settings
from app.services.advisor.generation import LangChainOllamaAnswerGenerator
from app.services.advisor.service import AcademicAdvisorService
from app.services.advisor.scope import AcademicScopePolicy
from app.services.retrieval.service import SimilaritySearchService
from app.services.structured.query_service import StructuredAcademicQueryService


def build_advisor_service(
    *,
    settings: Settings,
    structured_query_service: StructuredAcademicQueryService,
    retrieval_service: SimilaritySearchService,
) -> AcademicAdvisorService:
    """Wire Phase 4B while leaving data-provider construction at the app boundary."""
    return AcademicAdvisorService(
        structured_query_service=structured_query_service,
        retrieval_service=retrieval_service,
        answer_generator=LangChainOllamaAnswerGenerator.from_settings(settings),
        scope_policy=AcademicScopePolicy(supported_cohort=settings.cohort_name),
    )
