"""Gemini LLM service with retry logic and JSON validation."""

from __future__ import annotations

import asyncio
import json
import logging
import re
from typing import TypeVar

from pydantic import BaseModel, ValidationError

from app.core.config import get_settings
from app.core.exceptions import LLMError, LLMRateLimitError

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)

_MAX_RETRIES = 3
_RETRY_DELAY_SECONDS = 1.5
_JSON_BLOCK_PATTERN = re.compile(r"```(?:json)?\s*(.*?)\s*```", re.DOTALL)


class LLMService:
    """Wrapper around the Google Gemini API with retries and JSON parsing."""

    def __init__(self) -> None:
        self._settings = get_settings()

    async def generate_json(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        response_model: type[T],
    ) -> T:
        """
        Call Gemini and parse the response into a validated Pydantic model.

        Raises:
            LLMError: On missing API key, invalid JSON, or validation failure.
            LLMRateLimitError: On rate-limit responses after retries exhausted.
        """
        if not self._settings.gemini_api_key:
            raise LLMError(
                "Gemini API key not configured",
                detail="Set GEMINI_API_KEY in your .env file.",
            )

        last_error: Exception | None = None
        for attempt in range(1, _MAX_RETRIES + 1):
            try:
                raw_text = await asyncio.to_thread(
                    self._call_gemini,
                    system_prompt,
                    user_prompt,
                )
                payload = self._extract_json(raw_text)
                return response_model.model_validate(payload)
            except LLMRateLimitError:
                raise
            except (ValidationError, json.JSONDecodeError, LLMError) as exc:
                last_error = exc
                logger.warning(
                    "Gemini JSON parse/validation failed attempt=%d/%d error=%s",
                    attempt,
                    _MAX_RETRIES,
                    exc,
                )
                if attempt < _MAX_RETRIES:
                    await asyncio.sleep(_RETRY_DELAY_SECONDS * attempt)

        raise LLMError(
            "Failed to generate valid JSON from Gemini",
            detail=str(last_error),
        )

    def _call_gemini(self, system_prompt: str, user_prompt: str) -> str:
        try:
            import google.generativeai as genai
        except ImportError as exc:
            raise LLMError(
                "google-generativeai package not installed",
                detail="Run: pip install google-generativeai",
            ) from exc

        genai.configure(api_key=self._settings.gemini_api_key)
        model = genai.GenerativeModel(
            model_name=self._settings.gemini_model,
            system_instruction=system_prompt,
        )

        try:
            response = model.generate_content(
                user_prompt,
                generation_config={
                    "temperature": 0.2,
                    "response_mime_type": "application/json",
                },
            )
        except Exception as exc:
            error_text = str(exc).lower()
            if "429" in error_text or "rate" in error_text:
                raise LLMRateLimitError(
                    "Gemini rate limit exceeded",
                    detail=str(exc),
                ) from exc
            raise LLMError("Gemini API call failed", detail=str(exc)) from exc

        text = getattr(response, "text", None)
        if not text:
            raise LLMError(
                "Empty response from Gemini",
                detail="The model returned no text content.",
            )
        return text

    def _extract_json(self, raw_text: str) -> dict:
        stripped = raw_text.strip()
        block_match = _JSON_BLOCK_PATTERN.search(stripped)
        candidate = block_match.group(1).strip() if block_match else stripped

        try:
            parsed = json.loads(candidate)
        except json.JSONDecodeError as exc:
            raise LLMError(
                "Invalid JSON in Gemini response",
                detail=str(exc),
            ) from exc

        if not isinstance(parsed, dict):
            raise LLMError(
                "Gemini response is not a JSON object",
                detail=f"Expected object, got {type(parsed).__name__}",
            )
        return parsed
