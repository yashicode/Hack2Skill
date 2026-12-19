"""Manage data: view saved records, set privacy labels, delete single records, or reset the whole dataset."""

from sqlite3 import Connection

import pandas as pd
import streamlit as st

from database.repository import delete_record, list_records, reset_dataset, update_privacy
from ingestion.models import PrivacyLevel


def render_manage_page(conn: Connection) -> None:
    st.header("Manage data")
    records = list_records(conn)
    st.write(f"{len(records)} records saved.")
    if not records:
        st.info("No records saved yet. Upload a file on the Upload data page.")
        return

    table = pd.DataFrame(
        [
            {
                "event_id": r.event_id,
                "date": r.event_date.isoformat() if r.event_date else "undated",
                "source": r.source_file,
                "location": r.source_location,
                "title or text": (r.title or r.description or "")[:80],
                "category": r.category,
                "privacy": r.privacy_level.value,
            }
            for r in records
        ]
    )
    st.dataframe(table)

    st.subheader("Privacy label")
    st.caption("Records are private by default. Only shareable records appear in the report.")
    privacy_record = st.selectbox("Record", [r.event_id for r in records], key="privacy_record")
    new_level = st.selectbox(
        "Label",
        [PrivacyLevel.PRIVATE, PrivacyLevel.SHAREABLE],
        format_func=lambda level: level.value,
        key="privacy_level",
    )
    if st.button("Save privacy label"):
        update_privacy(conn, privacy_record, new_level)
        st.rerun()

    st.subheader("Delete one record")
    event_id = st.selectbox("Record to delete", [r.event_id for r in records])
    if st.button("Delete selected record"):
        if delete_record(conn, event_id):
            st.rerun()
        st.error("That record was not found. It may already be deleted.")

    st.subheader("Reset dataset")
    confirmed = st.checkbox("I understand this deletes every saved record and cannot be undone.")
    if st.button("Delete all records", disabled=not confirmed):
        reset_dataset(conn)
        st.rerun()