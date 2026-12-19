"""Shareable report page: preview the report, check what is excluded, and download it as Markdown."""

from sqlite3 import Connection

import streamlit as st

from database.repository import list_records
from reports.yearly_report import build_shareable_report


def render_report_page(conn: Connection) -> None:
    st.header("Shareable report")
    records = list_records(conn)
    years = sorted({r.event_date.year for r in records if r.event_date is not None})
    if not years:
        st.info("Upload dated records first, on the Upload data page.")
        return

    year = st.selectbox("Year", years, index=len(years) - 1, key="report_year")
    report = build_shareable_report(records, year)

    st.subheader("Privacy check")
    st.write(f"{report.included_count} shareable records are included.")
    st.write(
        f"{report.excluded_private_count} private records are excluded. "
        "Private records are never included in the report."
    )
    st.caption("To share a record, mark it as shareable on the Manage data page.")
    if report.included_count == 0:
        st.warning("No records are shareable yet, so the report is empty.")

    st.subheader("Preview")
    st.markdown(report.markdown)

    st.download_button(
        "Download as Markdown",
        data=report.markdown,
        file_name=f"year_in_review_{year}.md",
        mime="text/markdown",
        disabled=report.included_count == 0,
    )