"""Core tests. None of these calls Gemini: the model is replaced with a fake function."""

import json
from datetime import date
from decimal import Decimal

import pytest

from ai.insight_generator import InsightGenerationError, generate_insights
from ai.narrative_generator import generate_narrative
from analytics.monthly_analysis import monthly_report
from analytics.turning_points import find_turning_points
from evidence.evidence_store import build_evidence_index
from evidence.evidence_validator import Insight, validate_insights
from ingestion.models import EventRecord, PrivacyLevel, SourceType
from privacy.privacy_filter import records_for_ai
from ui.story_sections import count_real_turning_months

YEAR = 2026


def make_record(
    event_id,
    event_date,
    title,
    duration=30.0,
    privacy=PrivacyLevel.SHAREABLE,
    amount=None,
    currency=None,
):
    return EventRecord(
        event_id=event_id,
        event_date=date.fromisoformat(event_date) if event_date else None,
        source_type=SourceType.CALENDAR,
        source_file="test.csv",
        source_location="row 2",
        title=title,
        description="",
        category="Work",
        project_name=None,
        amount=Decimal(amount) if amount else None,
        currency=currency,
        duration_minutes=duration,
        privacy_level=privacy,
        evidence_ref=None,
    )


def make_insight(insight_id, claim, evidence_ids):
    return Insight(
        insight_id=insight_id, claim=claim, evidence_ids=evidence_ids, confidence="high"
    )


def test_valid_claim_is_accepted():
    index = build_evidence_index([make_record("e1", "2026-01-05", "Gym")], YEAR)
    result = validate_insights(
        [make_insight("i1", "Gym was recorded on 2026-01-05.", ["rec:e1"])], index
    )
    assert len(result.accepted) == 1
    assert result.rejected == []


def test_unknown_evidence_id_is_rejected():
    index = build_evidence_index([make_record("e1", "2026-01-05", "Gym")], YEAR)
    result = validate_insights([make_insight("i1", "Gym was recorded.", ["rec:missing"])], index)
    assert result.accepted == []
    assert "unknown evidence" in result.rejected[0][1]


def test_number_not_in_evidence_is_rejected():
    index = build_evidence_index([make_record("e1", "2026-01-05", "Gym")], YEAR)
    result = validate_insights([make_insight("i1", "Gym happened 7 times.", ["rec:e1"])], index)
    assert result.accepted == []
    assert "numbers not found" in result.rejected[0][1]


def test_wrong_date_is_rejected():
    index = build_evidence_index([make_record("e1", "2026-01-05", "Gym")], YEAR)
    result = validate_insights([make_insight("i1", "Gym was on 2026-05-01.", ["rec:e1"])], index)
    assert result.accepted == []
    assert "dates not found" in result.rejected[0][1]


def test_non_json_reply_raises_error():
    index = build_evidence_index([make_record("e1", "2026-01-05", "Gym")], YEAR)
    with pytest.raises(InsightGenerationError):
        generate_insights(lambda prompt: "not json", index)


def test_insights_keep_only_validated_claims():
    index = build_evidence_index([make_record("e1", "2026-01-05", "Gym")], YEAR)
    reply = json.dumps(
        [
            {
                "insight_id": "i1",
                "claim": "Gym was recorded on 2026-01-05.",
                "evidence_ids": ["rec:e1"],
                "confidence": "high",
            },
            {
                "insight_id": "i2",
                "claim": "Gym happened 9 times.",
                "evidence_ids": ["rec:e1"],
                "confidence": "low",
            },
        ]
    )
    result = generate_insights(lambda prompt: reply, index)
    assert len(result.accepted) == 1
    assert len(result.rejected) == 1


def test_narrative_keeps_title_and_drops_bad_sentences():
    index = build_evidence_index([make_record("e1", "2026-01-05", "Gym")], YEAR)
    reply = json.dumps(
        [
            {
                "insight_id": "title",
                "claim": "A quiet start to 2026.",
                "evidence_ids": ["rec:e1"],
                "confidence": "high",
            },
            {
                "insight_id": "opening_1",
                "claim": "Gym was recorded on 2026-01-05.",
                "evidence_ids": ["rec:e1"],
                "confidence": "high",
            },
            {
                "insight_id": "opening_2",
                "claim": "Gym happened 9 times.",
                "evidence_ids": ["rec:e1"],
                "confidence": "high",
            },
        ]
    )
    narrative = generate_narrative(lambda prompt: reply, index)
    assert narrative.title == "A quiet start to 2026."
    assert len(narrative.paragraphs) == 1
    assert narrative.rejected_count == 1


def test_gap_month_is_not_a_real_turning_point():
    records = [make_record(f"j{i}", f"2026-01-0{i + 1}", "Event") for i in range(3)]
    points = find_turning_points(monthly_report(records, YEAR))
    assert count_real_turning_months(points) == 0


def test_one_real_change_is_counted_once():
    jan = [make_record(f"j{i}", f"2026-01-0{i + 1}", "Event") for i in range(4)]
    feb = [make_record(f"f{i}", f"2026-02-0{i + 1}", "Event") for i in range(8)]
    points = find_turning_points(monthly_report(jan + feb, YEAR))
    real_points = [p for p in points if p.current_value > 0]
    assert len(real_points) == 2  # event count and minutes both rose by 100%
    assert count_real_turning_months(points) == 1


def test_private_records_are_excluded_unless_allowed():
    records = [
        make_record("s", "2026-01-05", "Shared", privacy=PrivacyLevel.SHAREABLE),
        make_record("p", "2026-01-06", "Private", privacy=PrivacyLevel.PRIVATE),
    ]
    assert len(records_for_ai(records, allow_private=False)) == 1
    assert len(records_for_ai(records, allow_private=True)) == 2