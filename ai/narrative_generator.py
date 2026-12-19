"""Opening reflection: the model writes short, evidence-cited claims, and only validated claims are shown."""

import json
from collections.abc import Callable
from dataclasses import dataclass

from pydantic import TypeAdapter, ValidationError

from ai.insight_generator import InsightGenerationError
from ai.prompts import RULES
from evidence.evidence_store import Evidence
from evidence.evidence_validator import Insight, validate_insights

INSIGHT_LIST = TypeAdapter(list[Insight])
TITLE_ID = "title"
LIMITATIONS_ID = "limitations"

NARRATIVE_TASK = (
    "Task: write a short annual review for the year in the evidence.\n"
    f'Return a JSON array of claims. Use insight_id "{TITLE_ID}" for the annual title, under 10 words.\n'
    "Then write 3 to 5 claims for the opening reflection, with insight_ids opening_1, opening_2 and so on. "
    "Cover major developments, important themes, significant activities, changes across the year, "
    "and areas that deserve attention.\n"
    f'Then add one claim with insight_id "{LIMITATIONS_ID}" that says what the records cannot show, '
    "for example months with no records, undated records, or events without durations.\n"
    "Rules for every claim: one plain sentence, cite evidence_ids, write numbers as digits, and use only "
    "numbers that appear in the cited evidence.\n"
    "A month with no records means nothing was logged. Do not describe it as inactivity or as a result.\n"
    "Do not repeat a monthly count as a finding unless it is the main point of the sentence."
)


@dataclass
class Narrative:
    title: str | None
    paragraphs: list[str]
    rejected_count: int


def build_narrative_prompt(evidence: list[Evidence]) -> str:
    lines = [
        f"- {item.evidence_id} | {item.description} | value: {item.value} | source: {item.source}"
        for item in evidence
    ]
    return f"{RULES}\n\n{NARRATIVE_TASK}\n\nEvidence:\n" + "\n".join(lines)


def generate_narrative(
    send_prompt: Callable[[str], str],
    index: dict[str, Evidence],
) -> Narrative:
    """send_prompt takes the prompt and returns the model's raw text."""
    raw = send_prompt(build_narrative_prompt(list(index.values())))

    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise InsightGenerationError(
            "The AI reply was not valid JSON, so the opening reflection was not used."
        ) from exc

    try:
        claims = INSIGHT_LIST.validate_python(data)
    except ValidationError as exc:
        raise InsightGenerationError(
            "The AI reply did not match the expected format, so the opening reflection was not used."
        ) from exc

    result = validate_insights(claims, index)

    title: str | None = None
    paragraphs: list[str] = []
    for claim in result.accepted:
        if claim.insight_id == TITLE_ID and title is None:
            title = claim.claim
        else:
            paragraphs.append(claim.claim)

    return Narrative(title=title, paragraphs=paragraphs, rejected_count=len(result.rejected))