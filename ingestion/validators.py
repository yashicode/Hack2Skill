"""Validation checks that run after normalization. Duplicates are reported, never removed automatically."""

from collections import defaultdict
from dataclasses import dataclass

from ingestion.models import EventRecord


@dataclass
class DuplicateGroup:
    event_ids: list[str]


def _fingerprint(record: EventRecord) -> tuple:
    """Content that identifies a record. event_id and source_location are excluded on purpose."""
    return (
        record.event_date,
        (record.title or "").lower(),
        (record.description or "").lower(),
        record.category,
        record.project_name,
        record.amount,
        record.currency,
        record.duration_minutes,
    )


def find_duplicates(records: list[EventRecord]) -> list[DuplicateGroup]:
    """Return one group per set of records with identical content. Records are not removed."""
    groups: dict[tuple, list[str]] = defaultdict(list)
    for record in records:
        groups[_fingerprint(record)].append(record.event_id)
    return [DuplicateGroup(event_ids=ids) for ids in groups.values() if len(ids) > 1]