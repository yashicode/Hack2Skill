"""Entry point for the Year-in-Review Analyst Streamlit app."""

from contextlib import closing
from sqlite3 import Connection

import streamlit as st

from ai.gemini_client import GeminiClientError, test_connection
from analytics.data_coverage import compute_coverage
from config.settings import Settings, load_settings
from database.db import get_connection
from database.repository import list_records
from ui.analysis_page import render_analysis_page
from ui.chapters import render_chapters
from ui.chat_page import render_chat_page
from ui.manage_page import render_manage_page
from ui.navigation import (
    PAGE_AI_ANALYST,
    PAGE_EXPLORE,
    PAGE_PLAN,
    PAGE_PRIVACY,
    PAGE_SHARE,
    PAGE_UPLOAD,
    select_page,
)
from ui.plan_page import render_plan_page
from ui.report_page import render_report_page
from ui.story_sections import (
    render_cover,
    render_opening_reflection,
    render_year_in_numbers,
    years_in_records,
)
from ui.styles import inject_global_styles
from ui.timeline import render_timeline
from ui.upload_page import render_upload_page


def render_setup(settings: Settings) -> None:
    st.subheader("Configuration status")
    st.write(f"Gemini model: `{settings.gemini_model}`")
    if settings.has_gemini_key:
        st.success("GEMINI_API_KEY is set.")
    else:
        st.info("GEMINI_API_KEY is not set. AI features are disabled.")

    st.subheader("Gemini connection test")
    if st.button("Test Gemini connection", disabled=not settings.has_gemini_key):
        try:
            with st.spinner("Calling Gemini..."):
                reply = test_connection(settings.gemini_api_key, settings.gemini_model)
            st.success(f"Connected. Model replied: {reply}")
        except GeminiClientError as exc:
            st.error(str(exc))


def render_home(settings: Settings, conn: Connection) -> None:
    records = list_records(conn)
    years = years_in_records(records)

    if not records:
        st.info("Your year starts here. Upload your records to begin exploring your story.")
    elif not years:
        st.info(
            "None of your saved records has a date yet, so there is no year to tell a story about."
        )
    else:
        year = st.selectbox("Year", years, index=len(years) - 1)
        coverage = compute_coverage(records, year)
        render_cover(year, coverage)
        st.divider()
        render_opening_reflection(records, year, settings)
        st.divider()
        render_year_in_numbers(records, year, coverage)
        st.divider()
        render_chapters(records, year)
        st.divider()
        render_timeline(records, year)

    st.divider()
    with st.expander("Setup and Gemini status"):
        render_setup(settings)


st.set_page_config(page_title="Year-in-Review Analyst", layout="wide")
inject_global_styles()
settings = load_settings()

page = select_page()

if page == PAGE_UPLOAD:
    with closing(get_connection()) as conn:
        render_upload_page(conn)
elif page == PAGE_AI_ANALYST:
    with closing(get_connection()) as conn:
        render_chat_page(conn)
elif page == PAGE_EXPLORE:
    with closing(get_connection()) as conn:
        render_analysis_page(conn)
elif page == PAGE_SHARE:
    with closing(get_connection()) as conn:
        render_report_page(conn)
elif page == PAGE_PLAN:
    with closing(get_connection()) as conn:
        render_plan_page(conn)
elif page == PAGE_PRIVACY:
    with closing(get_connection()) as conn:
        render_manage_page(conn)
else:
    with closing(get_connection()) as conn:
        render_home(settings, conn)