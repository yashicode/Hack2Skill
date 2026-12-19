"""Project analysis: event counts, recorded time, share of recorded time, and active months.

Shares describe the recorded minutes only. They are not a measure of productivity.
"""

from dataclasses import dataclass

import pandas as pd

from ingestion.models import EventRecord

NO_PROJECT = "(no project)"
COLUMNS = [
    "project_name",
    "event_count",
    "recorded_minutes",
    "share_pct",
    "first_month",
    "last_month",
]


@dataclass
class ProjectReport:
    table: pd.DataFrame  # One row per project, largest recorded time first.
    undated_count: int  # Records with no date. Excluded from the table.


def project_report(records: list[EventRecord], year: int) -> ProjectReport:
    dated = [r for r in records if r.event_date is not None and r.event_date.year == year]
    undated_count = sum(1 for r in records if r.event_date is None)

    frame = pd.DataFrame(
        [
            {
                "project_name": r.project_name or NO_PROJECT,
                "month": r.event_date.strftime("%Y-%m"),
                "duration_minutes": r.duration_minutes or 0.0,
            }
            for r in dated
        ],
        columns=["project_name", "month", "duration_minutes"],
    )
    if frame.empty:
        return ProjectReport(table=pd.DataFrame(columns=COLUMNS), undated_count=undated_count)

    table = (
        frame.groupby("project_name")
        .agg(
            event_count=("month", "size"),
            recorded_minutes=("duration_minutes", "sum"),
            first_month=("month", "min"),
            last_month=("month", "max"),
        )
        .reset_index()
    )
    total_minutes = table["recorded_minutes"].sum()
    table["share_pct"] = (
        table["recorded_minutes"] / total_minutes * 100 if total_minutes > 0 else 0.0
    )
    table = table.sort_values("recorded_minutes", ascending=False).reset_index(drop=True)

    return ProjectReport(table=table[COLUMNS], undated_count=undated_count)