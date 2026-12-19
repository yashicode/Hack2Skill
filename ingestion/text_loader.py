"""Read TXT and Markdown journals, split them into entries, and keep each entry's source location."""

import re
from dataclasses import dataclass
from datetime import date, datetime

from ingestion.models import EventRecord, SourceType

MAX_TEXT_BYTES = 2 * 1024 * 1024  # 2 MB upload limit.

# A first line that is only a date, optionally written as "## 2026-03-14" or "Date: 2026-03-14".
_DATE_LINE = re.compile(r"^(?:#+\s*|date:\s*)?(\d{4}-\d{2}-\d{2})\s*:?\s*$", re.IGNORECASE)


@dataclass
class TextEntry:
    paragraph_number: int
    text: str  # Original text, unchanged.
    event_date: date | None  # Only set when the entry's first line states a real date.


def read_text(raw: bytes) -> str:
    """Decode uploaded text. Invalid UTF-8 is rejected rather than guessed at."""
    if len(raw) > MAX_TEXT_BYTES:
        raise ValueError(f"File is larger than {MAX_TEXT_BYTES // (1024 * 1024)} MB.")
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError("The file is not valid UTF-8 text.") from exc


def split_entries(text: str) -> list[TextEntry]:
    """Split on blank lines. Each non-empty block becomes one entry, numbered in order."""
    entries: list[TextEntry] = []
    blocks = re.split(r"\n\s*\n", text.replace("\r\n", "\n"))
    number = 0
    for block in blocks:
        body = block.strip("\n")
        if not body.strip():
            continue
        number += 1

        event_date = None
        match = _DATE_LINE.match(body.split("\n", 1)[0].strip())
        if match:
            try:
                event_date = datetime.strptime(match.group(1), "%Y-%m-%d").date()
            except ValueError:
                event_date = None  # Not a real calendar date (e.g. 2026-02-31), so it is ignored.

        entries.append(TextEntry(paragraph_number=number, text=body, event_date=event_date))
    return entries


def entries_to_records(entries: list[TextEntry], source_file: str) -> list[EventRecord]:
    """Convert text entries into EventRecord objects. Undated entries are kept."""
    return [
        EventRecord(
            event_id=f"{source_file}:paragraph{entry.paragraph_number}",
            event_date=entry.event_date,
            source_type=SourceType.JOURNAL,
            source_file=source_file,
            source_location=f"paragraph {entry.paragraph_number}",
            description=entry.text,
        )
        for entry in entries
    ]