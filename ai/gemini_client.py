"""Thin wrapper around the official google-genai SDK."""

from google import genai
from google.genai import errors as genai_errors
from google.genai import types as genai_types


class GeminiClientError(Exception):
    """Raised when a Gemini request fails. The message is safe to show in the UI."""


def test_connection(api_key: str | None, model: str) -> str:
    """Send one tiny prompt and return the model's reply text."""
    return _send(api_key, model, "Reply with the single word: OK", json_output=False)


def generate_json(api_key: str | None, model: str, prompt: str) -> str:
    """Send a prompt and return the raw reply, requested as JSON."""
    return _send(api_key, model, prompt, json_output=True)


def _send(api_key: str | None, model: str, prompt: str, json_output: bool) -> str:
    if not api_key:
        raise GeminiClientError("No API key configured.")

    config = (
        genai_types.GenerateContentConfig(response_mime_type="application/json")
        if json_output
        else None
    )
    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model=model,
            contents=prompt,
            config=config,
        )
    except genai_errors.APIError as exc:
        raise GeminiClientError(f"Gemini API error {exc.code}: {exc.message}") from exc
    except Exception as exc:
        raise GeminiClientError(f"Unexpected error: {type(exc).__name__}") from exc

    text = (response.text or "").strip()
    if not text:
        raise GeminiClientError("Gemini returned an empty response.")
    return text