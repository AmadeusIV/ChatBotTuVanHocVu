"""Structured curriculum data loading."""

from app.services.curriculum.loader import load_curriculum_csv
from app.services.curriculum.models import CourseRecord
from app.services.curriculum.service import (
    CurriculumLookupResult,
    CurriculumLookupService,
)

__all__ = [
    "CourseRecord",
    "CurriculumLookupResult",
    "CurriculumLookupService",
    "load_curriculum_csv",
]
