"""Story chapters: the year split into quarters, with calculated facts for each."""

import calendar
from collections import Counter, defaultdict
from decimal import Decimal

import streamlit as st

from analytics.monthly_analysis import monthly_report
from ingestion.models import EventRecord
from ui.charts import monthly_events_chart

CHAPTERS = [
    ("Chapter 1", "January to March", [1, 2, 3]),
    ("Chapter 2", "April to June", [4, 5, 6]),
    ("Chapter 3", "July to September", [7, 8, 9]),
    ("Chapter 4", "October to December", [10, 11, 12]),
]


def render_chapters(records: list[EventRecord], year: int) -> None:
    st.markdown("## The chapters of your year")
    st.caption(
        "Each chapter is calculated from your saved records. "
        "Months with no records are shown as gaps, not as inactivity."
    )
    monthly_table = monthly_report(records, year).table
    for title, span, months in CHAPTERS:
        _render_chapter(title, span, months, records, year, monthly_table)


def _render_chapter(
    title: str,
    span: str,
    months: list[int],
    records: list[EventRecord],
    year: int,
    monthly_table,
) -> None:
    chapter_records = [
        r
        for r in records
        if r.event_date is not None
        and r.event_date.year == year
        and r.event_date.month in months
    ]

    with st.container(border=True):
        st.markdown(f"### {title}: {span}")
        if not chapter_records:
            st.write("Limited records are available for this period.")
            return

        active_months = {r.event_date.month for r in chapter_records}
        st.write(
            f"{len(chapter_records)} recorded events across {len(active_months)} of 3 months."
        )

        top_categories = Counter(
            r.category or "uncategorized" for r in chapter_records
        ).most_common(3)
        st.write(
            "Most common categories: "
            + ", ".join(f"{name} ({count})" for name, count in top_categories)
            + "."
        )

        projects = sorted({r.project_name for r in chapter_records if r.project_name})
        st.write("Projects: " + (", ".join(projects) if projects else "none recorded") + ".")

        totals = _expense_totals(chapter_records)
        if totals:
            st.write(
                "Expenses, one total per currency: "
                + "; ".join(f"{cur} {amount}" for cur, amount in totals.items())
                + "."
            )

        minutes = sum(r.duration_minutes for r in chapter_records if r.duration_minutes)
        missing = sum(1 for r in chapter_records if not r.duration_minutes)
        st.write(f"Recorded time: {minutes:g} minutes. {missing} events have no duration.")

        month_keys = [f"{year}-{m:02d}" for m in months]
        st.plotly_chart(
            monthly_events_chart(monthly_table[monthly_table["month"].isin(month_keys)])
        )

        empty_months = [m for m in months if m not in active_months]
        if empty_months:
            names = ", ".join(calendar.month_name[m] for m in empty_months)
            st.caption(f"No records in {names}. These may be missing data.")

        with st.expander("Evidence: records in this chapter"):
            for r in sorted(chapter_records, key=lambda rec: rec.event_date):
                label = r.title or r.description or "(untitled)"
                st.write(
                    f"{r.event_date.isoformat()}: {label} "
                    f"({r.source_file}, {r.source_location})"
                )


def _expense_totals(records: list[EventRecord]) -> dict[str, Decimal]:
    totals: dict[str, Decimal] = defaultdict(Decimal)
    for r in records:
        if r.amount is not None and r.currency:
            totals[r.currency] += r.amount
    return dict(totals)