"""Data coverage: deterministic counts of what is known and what is missing. Calculated in Python, never by the AI."""

from dataclasses import dataclass

from ingestion.models import EventRecord


@dataclass
class Coverage:
    dated_in_year: int
    undated: int
    months_with_records: int
    missing_duration: int


def compute_coverage(records: list[EventRecord], year: int) -> Coverage:
    in_year = [r for r in records if r.event_date is not None and r.event_date.year == year]
    months = {r.event_date.month for r in in_year}
    return Coverage(
        dated_in_year=len(in_year),
        undated=sum(1 for r in records if r.event_date is None),
        months_with_records=len(months),
        missing_duration=sum(1 for r in in_year if r.duration_minutes is None),
    )