"""Next-year plan page: generate recommendations from the evidence, then review and edit them."""

from sqlite3 import Connection

import streamlit as st

from ai.gemini_client import GeminiClientError, generate_json
from config.settings import load_settings
from database.repository import list_records
from evidence.evidence_store import build_evidence_index
from planning.future_planner import PlanGenerationError, generate_plan
from privacy.privacy_filter import records_for_ai

PLAN_KEY = "plan_items"
REJECTED_KEY = "plan_rejected"


def render_plan_page(conn: Connection) -> None:
    st.header("Next-year plan")
    records = list_records(conn)
    years = sorted({r.event_date.year for r in records if r.event_date is not None})
    if not years:
        st.info("Upload dated records first, on the Upload data page.")
        return

    settings = load_settings()
    if not settings.has_gemini_key:
        st.info("Add GEMINI_API_KEY to your .env file to generate a plan.")
        return

    year = st.selectbox("Year", years, index=len(years) - 1, key="plan_year")
    allow_private = st.checkbox(
        "Send private records to Gemini for this plan",
        value=False,
        key="plan_allow_private",
        help="Private records are not sent unless you tick this box.",
    )
    st.caption("Edit any item below. Your edits stay on this page until you generate a new plan.")

    if st.button("Generate plan"):
        index = build_evidence_index(records_for_ai(records, allow_private), year)
        try:
            with st.spinner("Writing plan..."):
                result = generate_plan(
                    lambda prompt: generate_json(
                        settings.gemini_api_key, settings.gemini_model, prompt
                    ),
                    index,
                )
        except (GeminiClientError, PlanGenerationError) as exc:
            st.error(str(exc))
        else:
            st.session_state[PLAN_KEY] = [
                {
                    "include": True,
                    "goal": rec.goal,
                    "supporting_reason": rec.supporting_reason,
                    "specific_action": rec.specific_action,
                    "timeline": rec.timeline,
                    "success_indicator": rec.success_indicator,
                    "limitations": rec.limitations,
                    "evidence_ids": rec.evidence_ids,
                    "evidence_lines": [
                        f"`{i}`: {index[i].description} (value: {index[i].value}, source: {index[i].source})"
                        for i in rec.evidence_ids
                        if i in index
                    ],
                }
                for rec in result.accepted
            ]
            st.session_state[REJECTED_KEY] = [
                (rec.recommendation_id, why) for rec, why in result.rejected
            ]

    items = st.session_state.get(PLAN_KEY, [])
    if not items:
        st.write("No plan yet. Click 'Generate plan' to create one.")
    for number, item in enumerate(items):
        with st.container(border=True):
            item["include"] = st.checkbox("Include in plan", value=item["include"], key=f"inc_{number}")
            item["goal"] = st.text_input("Goal", value=item["goal"], key=f"goal_{number}")
            item["specific_action"] = st.text_input("Action", value=item["specific_action"], key=f"act_{number}")
            item["timeline"] = st.text_input("Timeline", value=item["timeline"], key=f"time_{number}")
            item["success_indicator"] = st.text_input(
                "Success indicator", value=item["success_indicator"], key=f"succ_{number}"
            )
            st.caption(f"Why: {item['supporting_reason']}")
            if item["limitations"]:
                st.caption(f"Limitations (AI-written, not verified): {item['limitations']}")
            with st.expander("Evidence"):
                for line in item["evidence_lines"]:
                    st.write(line)

    rejected = st.session_state.get(REJECTED_KEY, [])
    if rejected:
        with st.expander(f"{len(rejected)} recommendations rejected by validation"):
            for rec_id, reason in rejected:
                st.write(f"{rec_id} ({reason})")

    included = [item for item in items if item["include"]]
    if included:
        lines = [f"# Next-year plan, based on {year}", ""]
        for item in included:
            lines += [
                f"## {item['goal']}",
                f"- Why: {item['supporting_reason']}",
                f"- Action: {item['specific_action']}",
                f"- Timeline: {item['timeline']}",
                f"- Success indicator: {item['success_indicator']}",
                f"- Evidence: {', '.join(item['evidence_ids'])}",
                "",
            ]
        st.download_button(
            "Download plan as Markdown",
            data="\n".join(lines),
            file_name=f"next_year_plan_{year}.md",
            mime="text/markdown",
        )