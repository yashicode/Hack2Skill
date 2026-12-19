"""Turning-point detection: flags month-to-month changes in recorded activity and explains each one.

A flag shows that the recorded data changed noticeably. It does not show why the change happened.
"""

from dataclasses import dataclass

from analytics.monthly_analysis import MonthlyReport

CHANGE_THRESHOLD_PCT = 50.0  # Flag changes of at least 50% in either direction.
MIN_PREVIOUS_EVENTS = 2  # A month with fewer events is too small a base to compare against.


@dataclass
class TurningPoint:
    month: str
    metric: str
    previous_value: float
    current_value: float
    change_pct: float
    explanation: str
    limitations: str


def find_turning_points(report: MonthlyReport) -> list[TurningPoint]:
    table = report.table
    dated_count = report.total_count - report.undated_count
    limitations = (
        f"Based on {dated_count} dated records; {report.undated_count} undated records are excluded. "
        "A change in how much was logged can look like a change in activity."
    )

    points: list[TurningPoint] = []
    for i in range(1, len(table)):
        prev, cur = table.iloc[i - 1], table.iloc[i]
        if prev["event_count"] < MIN_PREVIOUS_EVENTS:
            continue

        for metric in ("event_count", "recorded_minutes"):
            before, after = float(prev[metric]), float(cur[metric])
            if before <= 0:
                continue
            change = (after - before) / before * 100
            if abs(change) < CHANGE_THRESHOLD_PCT:
                continue

            direction = "rose" if change > 0 else "fell"
            label = metric.replace("_", " ").capitalize()
            explanation = (
                f"{label} {direction} from {before:g} in {prev['month']} "
                f"to {after:g} in {cur['month']} ({change:+.1f}%)."
            )
            if after == 0:
                explanation += f" Nothing was recorded in {cur['month']}, which may mean missing data."

            points.append(
                TurningPoint(
                    month=cur["month"],
                    metric=metric,
                    previous_value=before,
                    current_value=after,
                    change_pct=round(change, 1),
                    explanation=explanation,
                    limitations=limitations,
                )
            )
    return points