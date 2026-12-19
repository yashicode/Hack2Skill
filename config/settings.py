"""Central configuration loaded from environment variables (.env)."""

import os
from dataclasses import dataclass

from dotenv import load_dotenv

# Read the .env file in the project root, if it exists.
load_dotenv()

# Placeholder default. Confirm the current model name in Google's Gemini API
# docs before Phase 4, then set it in .env as GEMINI_MODEL.
DEFAULT_GEMINI_MODEL = "gemini-2.0-flash"


@dataclass(frozen=True)
class Settings:
    gemini_api_key: str | None
    gemini_model: str

    @property
    def has_gemini_key(self) -> bool:
        return self.gemini_api_key is not None


def load_settings() -> Settings:
    """Read configuration. Missing values are allowed; the app keeps working without them."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip() or None
    model = os.getenv("GEMINI_MODEL", "").strip() or DEFAULT_GEMINI_MODEL
    return Settings(gemini_api_key=api_key, gemini_model=model)