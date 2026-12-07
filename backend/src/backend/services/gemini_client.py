# noqa: EXE002
"""Shared Gemini helper with model fallback.

The free tier regularly answers 503 (model overloaded) or 429 (quota). Instead of
failing the verification, try the next model in settings.GEMINI_FALLBACK_MODELS.
"""
import logging
from typing import Any

from google import genai
from google.genai import errors, types

from backend.core.config import settings

logger = logging.getLogger(__name__)

_RETRYABLE = {429, 500, 503, 504}
_client: genai.Client | None = None


def get_client() -> genai.Client:
    global _client
    if _client is None:
        _client = genai.Client(api_key=settings.GEMINI_API_KEY)
    return _client


def generate_with_fallback(
    primary_model: str, contents: Any, config: types.GenerateContentConfig | None = None
) -> types.GenerateContentResponse:
    """Call generate_content on primary_model, falling back on transient/quota errors."""
    models = [primary_model] + [m for m in settings.GEMINI_FALLBACK_MODELS if m != primary_model]
    last_exc: Exception | None = None
    for model in models:
        try:
            return get_client().models.generate_content(model=model, contents=contents, config=config)
        except errors.APIError as e:
            last_exc = e
            if getattr(e, "code", None) not in _RETRYABLE:
                raise
            logger.warning("Gemini model %s unavailable (%s); trying next fallback", model, e.code)
    assert last_exc is not None
    raise last_exc
