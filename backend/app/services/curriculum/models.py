from pydantic import BaseModel, ConfigDict, Field


class CourseRecord(BaseModel):
    """One validated course row from a curriculum dataset."""

    model_config = ConfigDict(frozen=True)

    sequence_number: int = Field(ge=1)
    course_code: str = Field(min_length=1)
    course_name: str = Field(min_length=1)
    semester: str = Field(min_length=1)
    course_type: str = Field(min_length=1)
    elective_group: str | None = None
    credits: int = Field(ge=0)
    theory_hours: int | None = Field(default=None, ge=0)
    practice_hours: int | None = Field(default=None, ge=0)
    prerequisite_courses: tuple[str, ...] = ()
    prior_courses: tuple[str, ...] = ()
    notes: str | None = None
    program: str = Field(min_length=1)
    cohort: str = Field(min_length=1)
    source_document_id: str = Field(min_length=1)
