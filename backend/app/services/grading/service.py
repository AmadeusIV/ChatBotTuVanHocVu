from collections.abc import Sequence
from decimal import Decimal, InvalidOperation

from pydantic import BaseModel, ConfigDict

from app.services.grading.models import GradeConversionRecord
from app.services.structured.models import StructuredSourceMetadata


class GradeConversionLookupResult(BaseModel):
    """One exact numeric conversion plus its source."""

    model_config = ConfigDict(frozen=True)

    conversion: GradeConversionRecord
    source: StructuredSourceMetadata


class GradeLetterLookupResult(BaseModel):
    """All table rows carrying one exact grade letter plus their source."""

    model_config = ConfigDict(frozen=True)

    letter_grade: str
    conversions: tuple[GradeConversionRecord, ...]
    source: StructuredSourceMetadata


class GradeScaleBand(BaseModel):
    """Observed min/max values for one letter, derived only from table rows."""

    model_config = ConfigDict(frozen=True)

    letter_grade: str
    ten_point_min: Decimal
    ten_point_max: Decimal
    four_point_min: Decimal
    four_point_max: Decimal
    record_count: int


class GradeScaleLookupResult(BaseModel):
    model_config = ConfigDict(frozen=True)

    bands: tuple[GradeScaleBand, ...]
    source: StructuredSourceMetadata


class GradeConversionLookupService:
    """Exact lookup over the available grade table; never interpolates values."""

    def __init__(
        self,
        records: Sequence[GradeConversionRecord],
        *,
        source: StructuredSourceMetadata,
    ) -> None:
        if not records:
            raise ValueError("At least one grade conversion record is required")
        if any(record.source_document_id != source.document_id for record in records):
            raise ValueError("Grade conversion records and source metadata do not match")
        self._source = source
        self._by_score = {record.ten_point_score: record for record in records}
        self._by_letter: dict[str, list[GradeConversionRecord]] = {}
        for record in records:
            self._by_letter.setdefault(record.letter_grade.casefold(), []).append(record)

    def find_by_score(
        self,
        score: Decimal | int | float | str,
    ) -> GradeConversionLookupResult | None:
        normalized_score = _to_decimal(score)
        record = self._by_score.get(normalized_score)
        if record is None:
            return None
        return GradeConversionLookupResult(conversion=record, source=self._source)

    def find_by_letter(self, letter_grade: str) -> GradeLetterLookupResult | None:
        normalized_letter = letter_grade.strip().casefold()
        records = self._by_letter.get(normalized_letter)
        if not records:
            return None
        return GradeLetterLookupResult(
            letter_grade=records[0].letter_grade,
            conversions=tuple(records),
            source=self._source,
        )

    def get_scale(self) -> GradeScaleLookupResult:
        """Summarize exact observed rows by grade letter without interpolation."""
        bands = tuple(
            GradeScaleBand(
                letter_grade=records[0].letter_grade,
                ten_point_min=min(item.ten_point_score for item in records),
                ten_point_max=max(item.ten_point_score for item in records),
                four_point_min=min(item.four_point_score for item in records),
                four_point_max=max(item.four_point_score for item in records),
                record_count=len(records),
            )
            for records in self._by_letter.values()
        )
        return GradeScaleLookupResult(bands=bands, source=self._source)


def _to_decimal(value: Decimal | int | float | str) -> Decimal:
    normalized = str(value).strip().replace(",", ".")
    try:
        return Decimal(normalized)
    except InvalidOperation as exc:
        raise ValueError(f"Invalid numeric score: {value!r}") from exc
