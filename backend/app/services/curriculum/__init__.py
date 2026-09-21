"""Structured curriculum data loading."""

from app.services.curriculum.loader import load_curriculum_csv
from app.services.curriculum.models import CourseRecord

__all__ = ["CourseRecord", "load_curriculum_csv"]
