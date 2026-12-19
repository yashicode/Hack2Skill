"""Save, read, delete and reset EventRecord rows in SQLite."""

import sqlite3
from datetime import date
from decimal import Decimal

from ingestion.models import EventRecord, PrivacyLevel, SourceType

_COLUMNS = (
    "event_id",
    "event_date",
    "source_type",
    "source_file",
    "source_location",
    "title",
    "description",
    "category",
    "project_name",
    "amount",
    "currency",
    "duration_minutes",
    "privacy_level",
    "evidence_ref",
)


def _to_row(record: EventRecord) -> tuple:
    return (
        record.event_id,
        record.event_date.isoformat() if record.event_date else None,
        record.source_type.value,
        record.source_file,
        record.source_location,
        record.title,
        record.description,
        record.category,
        record.project_name,
        str(record.amount) if record.amount is not None else None,
        record.currency,
        record.duration_minutes,
        record.privacy_level.value,
        record.evidence_ref,
    )


def _from_row(row: sqlite3.Row) -> EventRecord:
    data = dict(row)
    data["event_date"] = date.fromisoformat(data["event_date"]) if data["event_date"] else None
    data["source_type"] = SourceType(data["source_type"])
    data["amount"] = Decimal(data["amount"]) if data["amount"] is not None else None
    data["privacy_level"] = PrivacyLevel(data["privacy_level"])
    return EventRecord(**data)


def save_records(conn: sqlite3.Connection, records: list[EventRecord]) -> int:
    """Insert records. A record with an existing event_id replaces the old copy, so re-importing a file does not duplicate rows."""
    placeholders = ", ".join("?" for _ in _COLUMNS)
    sql = f"INSERT OR REPLACE INTO events ({', '.join(_COLUMNS)}) VALUES ({placeholders})"
    conn.executemany(sql, [_to_row(record) for record in records])
    conn.commit()
    return len(records)


def list_records(conn: sqlite3.Connection) -> list[EventRecord]:
    """Return all records, dated ones first in date order, then undated ones."""
    rows = conn.execute(
        "SELECT * FROM events ORDER BY event_date IS NULL, event_date, event_id"
    ).fetchall()
    return [_from_row(row) for row in rows]


def delete_record(conn: sqlite3.Connection, event_id: str) -> bool:
    """Delete one record. Returns True if a row was removed."""
    cursor = conn.execute("DELETE FROM events WHERE event_id = ?", (event_id,))
    conn.commit()
    return cursor.rowcount > 0


def reset_dataset(conn: sqlite3.Connection) -> int:
    """Delete every record. Returns how many were removed."""
    cursor = conn.execute("DELETE FROM events")
    conn.commit()
    return cursor.rowcount

def update_privacy(conn: sqlite3.Connection, event_id: str, level: PrivacyLevel) -> bool:
    """Set a record's privacy label. Returns True if the record exists."""
    cursor = conn.execute(
        "UPDATE events SET privacy_level = ? WHERE event_id = ?",
        (level.value, event_id),
    )
    conn.commit()
    return cursor.rowcount > 0