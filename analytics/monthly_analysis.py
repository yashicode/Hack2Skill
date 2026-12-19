"""Monthly analysis: event counts, recorded minutes, month-to-month change, and months that stand out.

These figures describe what was recorded. They are not measures of productivity or stress.
"""

from dataclasses import dataclass

import pandas as pd

from ingestion.models import EventRecord

# Months more than this many standard deviations from the yearly average are flagged.
FLAG_STD_THRESHOLD = 1.0


@dataclass
class MonthlyReport:
    table: pd.DataFrame  # One row per month of the selected year.
    undated_count: int  # Records with no date. They are not in the monthly table.
    total_count: int  # Every record that was passed in.


def monthly_report(records: list[EventRecord], year: int) -> MonthlyReport:
    dated = [r for r in records if r.event_date is not None and r.event_date.year == year]
    all_months = [f"{year}-{m:02d}" for m in range(1, 13)]

    frame = pd.DataFrame(
        {
            "month": [r.event_date.strftime("%Y-%m") for r in dated],
            "duration_minutes": [r.duration_minutes or 0.0 for r in dated],
        }
    )
    grouped = frame.groupby("month").agg(
        event_count=("month", "size"),
        recorded_minutes=("duration_minutes", "sum"),
    )
    # Months with no records still appear, with zero counts.
    table = grouped.reindex(pd.Index(all_months, name="month"), fill_value=0).reset_index()

    previous = table["event_count"].shift(1)
    table["change_pct"] = ((table["event_count"] - previous) / previous * 100).where(previous > 0)

    mean = table["event_count"].mean()
    std = table["event_count"].std(ddof=0)

    def describe_flag(row: pd.Series) -> str | None:
        count = row["event_count"]
        if count == 0:
            return "no records (may be missing data)"
        if std == 0 or pd.isna(std):
            return None
        if count > mean + FLAG_STD_THRESHOLD * std:
            return "unusually high"
        if count < mean - FLAG_STD_THRESHOLD * std:
            return "unusually low"
        return None

    table["flag"] = table.apply(describe_flag, axis=1)

    return MonthlyReport(
        table=table,
        undated_count=sum(1 for r in records if r.event_date is None),
        total_count=len(records),
    )