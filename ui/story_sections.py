"""Homepage story sections: the cover, the opening reflection and the year in numbers.

Calculated figures come from Python. The opening reflection is AI-written, and each
sentence is checked against the records before it is shown.
"""

import streamlit as st

from ai.gemini_client import GeminiClientError, generate_json
from ai.insight_generator import InsightGenerationError
from ai.narrative_generator import Narrative, generate_narrative
from analytics.data_coverage import Coverage
from analytics.monthly_analysis import monthly_report
from analytics.turning_points import TurningPoint, find_turning_points
from config.settings import Settings
from evidence.evidence_store import build_evidence_index
from ingestion.models import EventRecord
from privacy.privacy_filter import records_for_ai

NARRATIVE_KEY = "narratives_by_year"


def years_in_records(records: list[EventRecord]) -> list[int]:
    """Return the sorted years that have at least one dated record."""
    return sorted({r.event_date.year for r in records if r.event_date is not None})


def count_real_turning_months(points: list[TurningPoint]) -> int:
    """Count each month once, and skip drops into months with no records.

    A drop to zero reports a gap, not a change in activity. A single month can be
    flagged for both event count and recorded minutes, so count distinct months.
    """
    return len({p.month for p in points if p.current_value > 0})


def render_cover(year: int, coverage: Coverage) -> None:
    st.markdown(
        '<div class="yir-hero">'
        '<p class="yir-eyebrow">Year in review</p>'
        f"<h1>Your {year} in review</h1>"
        "<p>An exploration of the projects, experiences, patterns and turning points "
        "that shaped your year.</p>"
        "</div>",
        unsafe_allow_html=True,
    )
    st.caption(
        f"{coverage.months_with_records} of 12 months have records. "
        f"{coverage.dated_in_year} records are dated in {year}."
    )
def render_opening_reflection(
    records: list[EventRecord], year: int, settings: Settings
) -> None:
    st.markdown("### Opening reflection")
    if not settings.has_gemini_key:
        st.info(
            "Add GEMINI_API_KEY to your .env file to write the AI opening. "
            "The figures on this page work without it."
        )
        return

    allow_private = st.checkbox(
        "Send private records to Gemini for this reflection",
        value=False,
        key="story_allow_private",
        help="Private records are not sent unless you tick this box.",
    )

    if NARRATIVE_KEY not in st.session_state:
        st.session_state[NARRATIVE_KEY] = {}
    stored: dict = st.session_state[NARRATIVE_KEY]

    if st.button("Write opening reflection", key="story_narrative_button"):
        index = build_evidence_index(records_for_ai(records, allow_private), year)
        try:
            with st.spinner("Organizing your records and identifying patterns..."):
                narrative = generate_narrative(
                    lambda prompt: generate_json(
                        settings.gemini_api_key, settings.gemini_model, prompt
                    ),
                    index,
                )
        except (GeminiClientError, InsightGenerationError) as exc:
            st.error(str(exc))
            return
        stored[year] = {"narrative": narrative, "private_included": allow_private}

    saved = stored.get(year)
    if saved is None:
        st.caption("AI-written. Each sentence is checked against your records before it is shown.")
        return
    _show_narrative(saved["narrative"], saved["private_included"])


def _show_narrative(narrative: Narrative, private_included: bool) -> None:
    st.caption("AI-written. Each sentence is checked against your records before it is shown.")
    if narrative.title:
        st.markdown(f"#### {narrative.title}")
    else:
        st.caption("A title could not be checked against your records, so none is shown.")

    if not narrative.paragraphs:
        st.write("No sentence passed the check, so no opening text is shown.")
    for paragraph in narrative.paragraphs:
        st.write(paragraph)

    scope = (
        "Private records were included."
        if private_included
        else "Private records were not sent, so this reflects shareable records only."
    )
    st.caption(
        f"{narrative.rejected_count} sentences were removed because they did not match "
        f"your records. {scope}"
    )


def render_year_in_numbers(
    records: list[EventRecord], year: int, coverage: Coverage
) -> None:
    points = find_turning_points(monthly_report(records, year))

    st.markdown("### A year in numbers")
    col_events, col_months, col_points, col_duration = st.columns(4)
    col_events.metric("Dated events", coverage.dated_in_year)
    col_months.metric("Months with records", f"{coverage.months_with_records} of 12")
    col_points.metric("Turning points", count_real_turning_months(points))
    col_duration.metric("Events without duration", coverage.missing_duration)

    st.caption(
        f"{coverage.undated} records have no date and are not counted above. "
        "Months with no records are not counted as turning points, "
        "because they may mean missing data. "
        "A missing record does not mean an event did not happen."
    )