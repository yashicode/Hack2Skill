"""Yearly analysis page: trends, turning points, activity, projects, expenses and AI insights."""

from sqlite3 import Connection

import streamlit as st

from ai.gemini_client import GeminiClientError, generate_json
from ai.insight_generator import InsightGenerationError, generate_insights
from analytics.activity_analysis import activity_report
from analytics.data_coverage import compute_coverage
from analytics.expense_analysis import expense_report
from analytics.monthly_analysis import monthly_report
from analytics.project_analysis import project_report
from analytics.turning_points import find_turning_points
from config.settings import load_settings
from database.repository import list_records
from evidence.evidence_store import Evidence, build_evidence_index
from evidence.evidence_validator import ValidationResult
from privacy.privacy_filter import records_for_ai
from ui.charts import category_chart, monthly_events_chart, monthly_expenses_chart


def render_analysis_page(conn: Connection) -> None:
    st.header("Yearly analysis")
    records = list_records(conn)
    if not records:
        st.info("No data yet. Upload a file on the Upload data page.")
        return

    years = sorted({r.event_date.year for r in records if r.event_date is not None})
    if not years:
        st.info("None of the saved records has a date, so there is nothing to analyze by year.")
        return
    year = st.selectbox("Year", years, index=len(years) - 1)
    coverage = compute_coverage(records, year)
    st.subheader("Data coverage (calculated)")
    st.write(
        f"{coverage.dated_in_year} records dated in {year}, "
        f"{coverage.months_with_records} of 12 months with records, "
        f"{coverage.undated} undated records, "
        f"{coverage.missing_duration} events without a duration."
    )

    # Monthly trends and turning points
    monthly = monthly_report(records, year)
    st.subheader("Monthly trends")
    st.plotly_chart(monthly_events_chart(monthly.table))
    st.caption(
        f"{monthly.undated_count} records have no date and are not included in these charts."
    )

    st.subheader("Turning points")
    points = find_turning_points(monthly)
    if not points:
        st.write("No month-to-month change met the threshold.")
    for point in points:
        st.write(f"- {point.explanation}")
        st.caption(point.limitations)

    # Activity
    activity = activity_report(records, year)
    st.subheader("Activity")
    if activity.category_table.empty:
        st.write("No dated records for this year.")
    else:
        st.plotly_chart(category_chart(activity.category_table))
        st.dataframe(activity.category_table)
        st.write(f"Duration statistics (minutes): {activity.duration_stats}")
        st.caption(
            f"{activity.missing_duration_count} events have no duration. "
            f"Active months: {activity.active_months}. "
            f"Average events per active month: {activity.events_per_active_month}."
        )

    # Projects
    st.subheader("Projects")
    projects = project_report(records, year)
    if projects.table.empty:
        st.write("No dated records for this year.")
    else:
        st.dataframe(projects.table)
    st.caption(f"{projects.undated_count} undated records are excluded from project figures.")

    # Expenses: each currency is shown separately and never added to another.
    st.subheader("Expenses (never combined across currencies)")
    expenses = expense_report(records, year)
    if expenses.totals_by_currency.empty:
        st.write("No dated expenses for this year.")
    else:
        st.plotly_chart(monthly_expenses_chart(expenses.monthly_by_currency))
        # Totals are shown as text so the exact decimal values display unchanged.
        st.dataframe(expenses.totals_by_currency.assign(total=lambda d: d["total"].astype(str)))
        st.dataframe(expenses.by_category.assign(total=lambda d: d["total"].astype(str)))
    if expenses.undated_count:
        st.caption(f"{expenses.undated_count} expenses have no date and are excluded.")

    # AI insights
    st.subheader("AI insights")
    settings = load_settings()
    allow_private = st.checkbox(
        "Send private records to Gemini for this analysis",
        value=False,
        help="Private records are not sent unless you tick this box.",
    )
    if not settings.has_gemini_key:
        st.info("Add GEMINI_API_KEY to your .env file to generate AI insights. The figures above work without it.")
    elif st.button("Generate AI insights"):
        index = build_evidence_index(records_for_ai(records, allow_private), year)
        try:
            with st.spinner("Asking Gemini..."):
                result = generate_insights(
                    lambda prompt: generate_json(
                        settings.gemini_api_key, settings.gemini_model, prompt
                    ),
                    index,
                )
        except (GeminiClientError, InsightGenerationError) as exc:
            st.error(str(exc))
        else:
            _show_insights(result, index)


def _show_insights(result: ValidationResult, index: dict[str, Evidence]) -> None:
    if not result.accepted:
        st.write("No insight passed validation.")

    for insight in result.accepted:
        with st.container(border=True):
            st.markdown(f"**{insight.claim}** (confidence: {insight.confidence})")
            if insight.interpretation:
                st.write(f"Interpretation: {insight.interpretation}")
            if insight.limitations:
                st.caption(f"AI-written limitations (not verified): {insight.limitations}")
            if insight.recommended_action:
                st.write(f"Suggested action: {insight.recommended_action}")
            with st.expander("Evidence"):
                for evidence_id in insight.evidence_ids:
                    item = index[evidence_id]
                    st.write(
                        f"`{item.evidence_id}`: {item.description} "
                        f"(value: {item.value}, source: {item.source})"
                    )

    if result.rejected:
        with st.expander(f"{len(result.rejected)} insights rejected by validation"):
            for insight, reason in result.rejected:
                st.write(f"{insight.insight_id}: {insight.claim} ({reason})")