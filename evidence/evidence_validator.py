"""Insight schema and validation. An insight is accepted only if its cited IDs exist and its numbers and dates match the evidence."""

import re
from dataclasses import dataclass, field
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from evidence.evidence_store import Evidence

NUMBER = re.compile(r"\d+(?:\.\d+)?")
DATE = re.compile(r"\d{4}-\d{2}(?:-\d{2})?")


class Insight(BaseModel):
    model_config = ConfigDict(extra="forbid")

    insight_id: str
    claim: str = Field(min_length=1)
    evidence_ids: list[str] = Field(min_length=1)
    interpretation: str = ""
    confidence: Literal["high", "medium", "low"]
    limitations: str = ""
    recommended_action: str = ""


@dataclass
class ValidationResult:
    accepted: list[Insight] = field(default_factory=list)
    rejected: list[tuple[Insight, str]] = field(default_factory=list)


def validate_insights(insights: list[Insight], index: dict[str, Evidence]) -> ValidationResult:
    """Accept an insight only if its cited IDs exist and every number and date in its claim appears in the cited evidence."""
    result = ValidationResult()
    for insight in insights:
        missing = [i for i in insight.evidence_ids if i not in index]
        if missing:
            result.rejected.append((insight, f"cites unknown evidence: {', '.join(missing)}"))
            continue

        cited_text = " ".join(
            f"{index[i].description} {index[i].value}" for i in insight.evidence_ids
        )

        cited_numbers = set(NUMBER.findall(cited_text))
        unsupported_numbers = [n for n in NUMBER.findall(insight.claim) if n not in cited_numbers]
        if unsupported_numbers:
            result.rejected.append(
                (insight, f"numbers not found in cited evidence: {', '.join(unsupported_numbers)}")
            )
            continue

        # Dates are checked as whole strings, so 2026-05-01 is not matched by the digits from 2026-01-05.
        unsupported_dates = [d for d in DATE.findall(insight.claim) if d not in cited_text]
        if unsupported_dates:
            result.rejected.append(
                (insight, f"dates not found in cited evidence: {', '.join(unsupported_dates)}")
            )
            continue

        result.accepted.append(insight)
    return result