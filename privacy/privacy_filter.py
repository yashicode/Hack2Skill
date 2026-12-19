"""Privacy rules for AI use. Private records are sent to Gemini only when the user explicitly allows it."""

from ingestion.models import EventRecord, PrivacyLevel


def records_for_ai(records: list[EventRecord], allow_private: bool) -> list[EventRecord]:
    """Return the records that may be sent to Gemini."""
    if allow_private:
        return list(records)
    return [r for r in records if r.privacy_level == PrivacyLevel.SHAREABLE]