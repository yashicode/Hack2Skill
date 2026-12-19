"""Canonical record schema shared by every ingestion path."""

from datetime import date
from decimal import Decimal
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, model_validator


class SourceType(str, Enum):
    JOURNAL = "journal"
    CALENDAR = "calendar"
    EXPENSE = "expense"
    PROJECT = "project"
    RETROSPECTIVE = "retrospective"
    OTHER = "other"


class PrivacyLevel(str, Enum):
    PRIVATE = "private"
    SHAREABLE = "shareable"


class EventRecord(BaseModel):
    """One normalized item from the user's year. Optional fields stay None if the source lacks them."""

    model_config = ConfigDict(extra="forbid")

    event_id: str
    event_date: date | None = None  # Never invented. None when the source has no date.
    source_type: SourceType
    source_file: str
    source_location: str  # Traceability, e.g. "row 12" or "paragraph 3".
    title: str | None = None
    description: str | None = None
    category: str | None = None
    project_name: str | None = None
    amount: Decimal | None = None
    currency: str | None = None  # ISO 4217 code, e.g. "AED".
    duration_minutes: float | None = Field(default=None, ge=0)
    privacy_level: PrivacyLevel = PrivacyLevel.PRIVATE  # Default-private, per spec.
    evidence_ref: str | None = None

    @model_validator(mode="after")
    def amount_requires_currency(self):
        # The spec forbids combining currencies without an explicit conversion,
        # so an amount must always carry its currency.
        if self.amount is not None and not self.currency:
            raise ValueError("amount requires a currency")
        return self