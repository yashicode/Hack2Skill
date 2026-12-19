"""Turning points as a vertical timeline. Gaps in the record are listed separately, not as turning points."""

import calendar
from collections import Counter

import streamlit as st

from analytics.monthly_analysis import monthly_report
from analytics.turning_points import TurningPoint, find_turning_points
from ingestion.models import EventRecord

LOW_CONFIDENCE_BELOW = 5  # If the earlier month had fewer records than this, confidence is lower.
METRIC_NAMES = {"event_count": "Events", "recorded_minutes": "Recorded minutes"}


def render_timeline(records: list[EventRecord], year: int) -> None:
    points = find_turning_points(monthly_report(records, year))
    real = [p for p in points if p.current_value > 0]
    gaps = [p for p in points if p.current_value == 0]
    counts = Counter(
        r.event_date.month for r in records if r.event_date and r.event_date.year == year
    )

    st.markdown("## Turning points")
    st.caption(
        "A turning point is a change of at least 50% between two months that both have records."
    )

    if not real:
        st.write("No turning points were found in your records.")
    for number, (month, month_points) in enumerate(_group_by_month(real).items(), start=1):
        _render_milestone(number, month, month_points, year, counts)

    gap_months = _group_by_month(gaps)
    if gap_months:
        with st.expander(f"Gaps in the record ({len(gap_months)}), not counted as turning points"):
            for month_points in gap_months.values():
                for point in month_points:
                    st.write(point.explanation)


def _group_by_month(points: list[TurningPoint]) -> dict[str, list[TurningPoint]]:
    grouped: dict[str, list[TurningPoint]] = {}
    for point in points:
        grouped.setdefault(point.month, []).append(point)
    return grouped


def _render_milestone(
    number: int,
    month: str,
    points: list[TurningPoint],
    year: int,
    counts: Counter,
) -> None:
    month_number = int(month.split("-")[1])
    previous_key = f"{year}-{month_number - 1:02d}"
    previous_count = counts.get(month_number - 1, 0)
    confidence = (
        "lower, because the earlier month had only "
        f"{previous_count} records"
        if previous_count < LOW_CONFIDENCE_BELOW
        else f"higher, because the earlier month had {previous_count} records"
    )

    with st.container(border=True):
        st.markdown(f"### {number}. {calendar.month_name[month_number]} {year}")
        for point in points:
            st.write(point.explanation)
        st.write(
            "Why it was identified: the change is at least 50% between two months "
            "that both have records."
        )
        st.write(f"Confidence: {confidence}.")
        st.caption(f"Limitations: {points[0].limitations}")
        with st.expander("Evidence references"):
            st.write(f"`metric:monthly_events:{previous_key}`")
            st.write(f"`metric:monthly_events:{month}`")
            st.caption("The individual records in both months are listed under Yearly analysis.")