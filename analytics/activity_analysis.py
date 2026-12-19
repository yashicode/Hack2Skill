"""Activity analysis: category distribution, event frequency, and recorded-duration statistics.

These describe what was recorded. They are not measures of productivity or stress.
"""

from dataclasses import dataclass, field

import pandas as pd

from ingestion.models import EventRecord

UNCATEGORIZED = "(uncategorized)"
CATEGORY_COLUMNS = ["category", "event_count", "recorded_minutes", "share_of_events_pct"]


@dataclass
class ActivityReport:
    category_table: pd.DataFrame  # One row per category, most events first.
    duration_stats: dict[str, float | None] = field(default_factory=dict)
    missing_duration_count: int = 0  # Dated events in the year that have no duration.
    active_months: int = 0  # Months with at least one event.
    events_per_active_month: float = 0.0


def activity_report(records: list[EventRecord], year: int) -> ActivityReport:
    dated = [r for r in records if r.event_date is not None and r.event_date.year == year]
    if not dated:
        return ActivityReport(
            category_table=pd.DataFrame(columns=CATEGORY_COLUMNS),
            duration_stats={"count": 0, "mean": None, "median": None, "min": None, "max": None},
        )

    frame = pd.DataFrame(
        [
            {
                "category": r.category or UNCATEGORIZED,
                "month": r.event_date.strftime("%Y-%m"),
                "duration_minutes": r.duration_minutes,
            }
            for r in dated
        ],
        columns=["category", "month", "duration_minutes"],
    )

    grouped = (
        frame.groupby("category")
        .agg(
            event_count=("month", "size"),
            recorded_minutes=("duration_minutes", "sum"),
        )
        .reset_index()
        .sort_values("event_count", ascending=False)
        .reset_index(drop=True)
    )
    grouped["share_of_events_pct"] = (grouped["event_count"] / len(frame) * 100).round(1)

    durations = frame["duration_minutes"].dropna()
    if durations.empty:
        stats = {"count": 0, "mean": None, "median": None, "min": None, "max": None}
    else:
        stats = {
            "count": int(durations.size),
            "mean": round(float(durations.mean()), 1),
            "median": float(durations.median()),
            "min": float(durations.min()),
            "max": float(durations.max()),
        }

    active_months = frame["month"].nunique()
    return ActivityReport(
        category_table=grouped[CATEGORY_COLUMNS],
        duration_stats=stats,
        missing_duration_count=int(frame["duration_minutes"].isna().sum()),
        active_months=int(active_months),
        events_per_active_month=round(len(frame) / active_months, 1),
    )