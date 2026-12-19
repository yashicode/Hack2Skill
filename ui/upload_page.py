"""Upload page: read a CSV or text file, confirm the column mapping, validate, and save."""

from sqlite3 import Connection

import pandas as pd
import streamlit as st

from database.repository import save_records
from ingestion.csv_loader import COLUMN_ALIASES, detect_columns, read_csv
from ingestion.models import SourceType
from ingestion.normalizer import normalize_rows
from ingestion.text_loader import entries_to_records, read_text, split_entries
from ingestion.validators import find_duplicates

NOT_MAPPED = "(not mapped)"


def render_upload_page(conn: Connection) -> None:
    st.header("Upload data")
    st.caption(
        "Uploaded records are private by default. Files are read in memory, "
        "and only the normalized records are stored in the local database."
    )

    uploaded = st.file_uploader("Choose a CSV, TXT or Markdown file", type=["csv", "txt", "md"])
    if uploaded is None:
        return

    try:
        raw = uploaded.getvalue()
        if uploaded.name.lower().endswith(".csv"):
            _render_csv(conn, raw, uploaded.name)
        else:
            _render_text(conn, raw, uploaded.name)
    except ValueError as exc:
        st.error(str(exc))


def _render_csv(conn: Connection, raw: bytes, file_name: str) -> None:
    df = read_csv(raw)

    st.subheader("Preview")
    st.dataframe(df.head(20))

    st.subheader("Column mapping")
    st.caption("Columns were matched automatically. Change any that are wrong.")
    source_type = st.selectbox(
        "What kind of data is this?",
        list(SourceType),
        format_func=lambda s: s.value,
        key="csv_source_type",
    )

    columns = [NOT_MAPPED, *df.columns]
    detected = detect_columns(df)
    mapping: dict[str, str] = {}
    for field_name in COLUMN_ALIASES:
        default = detected.get(field_name)
        index = columns.index(default) if default in columns else 0
        choice = st.selectbox(
            field_name,
            columns,
            index=index,
            key=f"map_{file_name}_{field_name}",
        )
        if choice != NOT_MAPPED:
            mapping[field_name] = choice

    if st.button("Validate and save"):
        result = normalize_rows(df, mapping, source_type, file_name)
        saved = save_records(conn, result.records)
        st.success(f"Saved {saved} records from {file_name}.")

        if result.invalid:
            st.warning(f"{len(result.invalid)} rows were not saved. Details below.")
            st.dataframe(
                pd.DataFrame(
                    [{"row": item.row_number, "reason": item.reason} for item in result.invalid]
                )
            )

        duplicates = find_duplicates(result.records)
        if duplicates:
            st.warning(
                f"{len(duplicates)} groups of duplicate rows were saved. "
                "They are counted twice until you remove the extra copies."
            )
            for group in duplicates:
                st.write("Duplicate: " + ", ".join(group.event_ids))


def _render_text(conn: Connection, raw: bytes, file_name: str) -> None:
    text = read_text(raw)
    entries = split_entries(text)
    dated_count = sum(1 for entry in entries if entry.event_date is not None)

    st.subheader("Preview")
    st.write(
        f"Found {len(entries)} entries; {dated_count} have an explicit date. "
        "Undated entries are kept."
    )
    st.dataframe(
        pd.DataFrame(
            [
                {
                    "paragraph": entry.paragraph_number,
                    "date": entry.event_date,
                    "text": entry.text[:200],
                }
                for entry in entries
            ]
        )
    )

    if st.button("Save entries"):
        saved = save_records(conn, entries_to_records(entries, file_name))
        st.success(f"Saved {saved} entries from {file_name}.")