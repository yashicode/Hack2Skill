"""Read CSV uploads with pandas and detect which columns hold which fields."""

from io import BytesIO

import pandas as pd

MAX_CSV_BYTES = 5 * 1024 * 1024  # 5 MB upload limit.

# Canonical field -> header names we recognize (matched in lowercase, trimmed).
COLUMN_ALIASES: dict[str, tuple[str, ...]] = {
    "event_date": ("date", "event_date", "day"),
    "title": ("title", "name", "summary", "item"),
    "description": ("description", "notes", "details"),
    "category": ("category", "type", "tag"),
    "project_name": ("project", "project_name"),
    "amount": ("amount", "cost", "value"),
    "currency": ("currency", "ccy"),
    "duration_minutes": ("duration_minutes", "duration", "minutes"),
}


def read_csv(raw: bytes) -> pd.DataFrame:
    """Parse CSV bytes into a DataFrame. Every cell stays as text so no value is changed silently."""
    if len(raw) > MAX_CSV_BYTES:
        raise ValueError(f"File is larger than {MAX_CSV_BYTES // (1024 * 1024)} MB.")
    try:
        # utf-8-sig removes the byte-order mark that Excel sometimes adds to the first header.
        df = pd.read_csv(BytesIO(raw), dtype=str, encoding="utf-8-sig")
    except pd.errors.EmptyDataError as exc:
        raise ValueError("The CSV file is empty.") from exc
    except pd.errors.ParserError as exc:
        raise ValueError(f"The CSV file could not be parsed: {exc}") from exc

    df.columns = [str(col).strip().lower() for col in df.columns]
    return df


def detect_columns(df: pd.DataFrame) -> dict[str, str]:
    """Return {canonical field: actual column name} for every field we recognize.

    Fields with no matching header are left out, so the caller can ask the user to map them.
    """
    found: dict[str, str] = {}
    for field, aliases in COLUMN_ALIASES.items():
        for alias in aliases:
            if alias in df.columns:
                found[field] = alias
                break
    return found