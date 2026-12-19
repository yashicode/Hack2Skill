"""Turn raw CSV rows into validated EventRecord objects and report every row that fails."""

import math
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Any

import pandas as pd
from pydantic import ValidationError

from ingestion.models import EventRecord, SourceType

# Unambiguous formats only. Slash dates such as 03/04/2026 are not accepted,
# because they could mean March 4 or April 3.
DATE_FORMATS = ("%Y-%m-%d", "%d-%b-%Y", "%d %b %Y", "%b %d, %Y")


@dataclass
class InvalidRow:
    row_number: int
    reason: str
    raw: dict[str, Any]


@dataclass
class NormalizationResult:
    records: list[EventRecord] = field(default_factory=list)
    invalid: list[InvalidRow] = field(default_factory=list)


def _clean(value: Any) -> str | None:
    """Return a trimmed string, or None for empty and missing cells."""
    if value is None or pd.isna(value):
        return None
    text = str(value).strip()
    return text or None


def _cell(row: pd.Series, column_map: dict[str, str], field_name: str) -> str | None:
    column = column_map.get(field_name)
    return _clean(row[column]) if column else None


def parse_date(text: str) -> date | None:
    """Return the date for a recognized format, or None if no format matches."""
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None


def normalize_rows(
    df: pd.DataFrame,
    column_map: dict[str, str],
    source_type: SourceType,
    source_file: str,
) -> NormalizationResult:
    """Convert each row into an EventRecord, or report it as invalid."""
    result = NormalizationResult()

    for index, row in df.iterrows():
        row_number = int(index) + 2  # Row 1 is the header, so the first data row is row 2.
        raw = row.to_dict()
        reasons: list[str] = []

        # Date: optional, but if present it must be recognized.
        date_text = _cell(row, column_map, "event_date")
        event_date = None
        if date_text is not None:
            event_date = parse_date(date_text)
            if event_date is None:
                reasons.append(f"unrecognized date '{date_text}'")

        # Amount: must be a plain number with a dot as the decimal separator.
        amount_text = _cell(row, column_map, "amount")
        amount = None
        if amount_text is not None:
            try:
                amount = Decimal(amount_text)
            except InvalidOperation:
                reasons.append(f"amount '{amount_text}' is not a plain number")

        # Duration: optional, must be a finite number.
        duration_text = _cell(row, column_map, "duration_minutes")
        duration = None
        if duration_text is not None:
            try:
                duration = float(duration_text)
                if not math.isfinite(duration):
                    raise ValueError
            except ValueError:
                reasons.append(f"duration '{duration_text}' is not a number")

        # A row needs something to describe it.
        title = _cell(row, column_map, "title")
        description = _cell(row, column_map, "description")
        if title is None and description is None:
            reasons.append("row has no title or description")

        if reasons:
            result.invalid.append(InvalidRow(row_number, "; ".join(reasons), raw))
            continue

        currency = _cell(row, column_map, "currency")
        try:
            record = EventRecord(
                event_id=f"{source_file}:row{row_number}",
                event_date=event_date,
                source_type=source_type,
                source_file=source_file,
                source_location=f"row {row_number}",
                title=title,
                description=description,
                category=_cell(row, column_map, "category"),
                project_name=_cell(row, column_map, "project_name"),
                amount=amount,
                currency=currency.upper() if currency else None,
                duration_minutes=duration,
            )
        except ValidationError as exc:
            result.invalid.append(InvalidRow(row_number, exc.errors()[0]["msg"], raw))
            continue

        result.records.append(record)

    return result