"""Generate insights: send evidence to the model, parse its JSON reply, and keep only validated insights."""

import json
from collections.abc import Callable

from pydantic import TypeAdapter, ValidationError

from ai.prompts import build_insight_prompt
from evidence.evidence_store import Evidence
from evidence.evidence_validator import Insight, ValidationResult, validate_insights

INSIGHT_LIST = TypeAdapter(list[Insight])


class InsightGenerationError(Exception):
    """Raised when the AI reply cannot be used. The message is safe to show in the UI."""


def generate_insights(
    send_prompt: Callable[[str], str],
    index: dict[str, Evidence],
    question: str | None = None,
) -> ValidationResult:
    """send_prompt takes the prompt and returns the model's raw text.

    The model call is passed in, so this can be tested without an API key.
    """
    prompt = build_insight_prompt(list(index.values()), question)
    raw = send_prompt(prompt)

    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise InsightGenerationError("The AI reply was not valid JSON, so no insights were used.") from exc

    try:
        insights = INSIGHT_LIST.validate_python(data)
    except ValidationError as exc:
        raise InsightGenerationError("The AI reply did not match the expected insight format.") from exc

    return validate_insights(insights, index)