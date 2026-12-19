"""AI analyst page: ask questions about the year, challenge answers, and see the evidence behind each reply."""

from sqlite3 import Connection

import streamlit as st

from ai.chat_engine import answer_question
from ai.gemini_client import GeminiClientError, generate_json
from config.settings import load_settings
from database.repository import list_records
from evidence.evidence_store import build_evidence_index
from privacy.privacy_filter import records_for_ai

HISTORY_KEY = "chat_history"


def render_chat_page(conn: Connection) -> None:
    st.header("AI analyst")
    records = list_records(conn)
    years = sorted({r.event_date.year for r in records if r.event_date is not None})
    if not years:
        st.info("Upload dated records first, on the Upload data page.")
        return

    settings = load_settings()
    if not settings.has_gemini_key:
        st.info("Add GEMINI_API_KEY to your .env file to use the AI analyst.")
        return

    year = st.selectbox("Year", years, index=len(years) - 1, key="chat_year")
    allow_private = st.checkbox(
        "Send private records to Gemini for this chat",
        value=False,
        key="chat_allow_private",
        help="Private records are not sent unless you tick this box.",
    )
    st.caption(
        "Ask a question, or challenge an earlier answer, for example: "
        "'Challenge your last answer.' Each reply lists the evidence it used."
    )
    if st.button("Clear conversation"):
        st.session_state[HISTORY_KEY] = []
        st.rerun()

    turns: list[dict] = st.session_state.setdefault(HISTORY_KEY, [])

    # Handle a new question before drawing the conversation, so the reply appears in place.
    question = st.chat_input("Ask about your year, or challenge an answer")
    if question:
        index = build_evidence_index(records_for_ai(records, allow_private), year)
        history = [(t["question"], t["answer"] or t["rejected"]) for t in turns]
        try:
            with st.spinner("Thinking..."):
                result = answer_question(
                    lambda prompt: generate_json(
                        settings.gemini_api_key, settings.gemini_model, prompt
                    ),
                    index,
                    question,
                    history,
                )
        except GeminiClientError as exc:
            st.error(str(exc))
        else:
            if result.insight:
                insight = result.insight
                turns.append(
                    {
                        "question": question,
                        "answer": insight.claim,
                        "confidence": insight.confidence,
                        "interpretation": insight.interpretation,
                        "limitations": insight.limitations,
                        "cited": [index[i] for i in insight.evidence_ids if i in index],
                        "rejected": None,
                    }
                )
            else:
                turns.append(
                    {
                        "question": question,
                        "answer": None,
                        "confidence": None,
                        "interpretation": "",
                        "limitations": "",
                        "cited": [],
                        "rejected": result.rejected_reason,
                    }
                )

    for turn in turns:
        with st.chat_message("user"):
            st.write(turn["question"])
        with st.chat_message("assistant"):
            if turn["answer"] is None:
                st.warning(f"No reply was used. Reason: {turn['rejected']}")
                continue
            st.markdown(f"{turn['answer']}  \n*Confidence: {turn['confidence']}*")
            if turn["interpretation"]:
                st.write(f"Interpretation: {turn['interpretation']}")
            if turn["limitations"]:
                st.caption(f"Limitations (AI-written, not verified): {turn['limitations']}")
            with st.expander("Evidence used"):
                for item in turn["cited"]:
                    st.write(
                        f"`{item.evidence_id}`: {item.description} "
                        f"(value: {item.value}, source: {item.source})"
                    )