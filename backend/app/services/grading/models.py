from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class GradeConversionRecord(BaseModel):
    """One exact row from the source grade conversion table."""

    model_config = ConfigDict(frozen=True)

    sequence_number: int = Field(ge=1)
    letter_grade: str = Field(min_length=1)
    ten_point_score: Decimal = Field(ge=Decimal("0"), le=Decimal("10"))
    four_point_score: Decimal = Field(ge=Decimal("0"), le=Decimal("4"))
    source_document_id: str = Field(min_length=1)
