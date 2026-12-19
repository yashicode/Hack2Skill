"""Evidence index: every record and metric an insight can cite, looked up by a stable ID."""

from dataclasses import dataclass

from analytics.monthly_analysis import monthly_report
from ingestion.models import EventRecord


@dataclass(frozen=True)
class Evidence:
    evidence_id: str
    kind: str  # "record" or "metric"
    description: str
    source: str  # Where the value comes from, e.g. "journal.txt, paragraph 3".
    value: str  # Text form, so an AI claim can be checked against it exactly.


def build_evidence_index(records: list[EventRecord], year: int) -> dict[str, Evidence]:
    """Index every record and every monthly metric for the year under stable IDs."""
    index: dict[str, Evidence] = {}

    for record in records:
        evidence_id = f"rec:{record.event_id}"
        text = (record.title or record.description or "").strip()
        index[evidence_id] = Evidence(
            evidence_id=evidence_id,
            kind="record",
            description=text[:200],
            source=f"{record.source_file}, {record.source_location}",
            value=record.event_date.isoformat() if record.event_date else "undated",
        )

    report = monthly_report(records, year)
    for row in report.table.itertuples(index=False):
        evidence_id = f"metric:monthly_events:{row.month}"
        index[evidence_id] = Evidence(
            evidence_id=evidence_id,
            kind="metric",
            description=f"Recorded events in {row.month}",
            source=f"calculated from {report.total_count} records",
            value=str(int(row.event_count)),
        )

    return index


def lookup(
    index: dict[str, Evidence], evidence_ids: list[str]
) -> tuple[list[Evidence], list[str]]:
    """Return the evidence that exists, plus any IDs that don't. Missing IDs mean the claim must be rejected."""
    found = [index[i] for i in evidence_ids if i in index]
    missing = [i for i in evidence_ids if i not in index]
    return found, missing