"""Structured grade conversion data and exact lookup services."""

from app.services.grading.loader import load_grade_conversion_csv
from app.services.grading.models import GradeConversionRecord
from app.services.grading.service import (
    GradeConversionLookupResult,
    GradeConversionLookupService,
    GradeLetterLookupResult,
    GradeScaleLookupResult,
)

__all__ = [
    "GradeConversionLookupResult",
    "GradeConversionLookupService",
    "GradeConversionRecord",
    "GradeLetterLookupResult",
    "GradeScaleLookupResult",
    "load_grade_conversion_csv",
]
