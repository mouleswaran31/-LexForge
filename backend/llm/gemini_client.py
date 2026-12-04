from typing import Any, Protocol, TypeVar

from google import genai
from google.genai import types
from pydantic import BaseModel

from backend.config import Settings

T = TypeVar("T", bound=BaseModel)


class GeminiNotConfiguredError(Exception):
    """Raised when GOOGLE_API_KEY is missing for live Gemini reasoning."""


class LLMClientProtocol(Protocol):
    @property
    def is_configured(self) -> bool: ...
    def generate_structured(
        self, *, system_prompt: str, user_prompt: str, response_schema: type[T]
    ) -> T: ...
    def embed_text(self, text: str) -> list[float]: ...


class GeminiClient:
    """Direct Gemini API client using google-genai (no Google ADK)."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._client: genai.Client | None = None

    @property
    def is_configured(self) -> bool:
        return bool(self.settings.google_api_key.strip())

    def _get_client(self) -> genai.Client:
        if not self.is_configured:
            raise GeminiNotConfiguredError(
                "GOOGLE_API_KEY is not configured on the server. Set GOOGLE_API_KEY to run Gemini agent reasoning."
            )
        if self._client is None:
            self._client = genai.Client(api_key=self.settings.google_api_key.strip())
        return self._client

    def generate_structured(
        self, *, system_prompt: str, user_prompt: str, response_schema: type[T]
    ) -> T:
        client = self._get_client()
        response = client.models.generate_content(
            model=self.settings.gemini_model,
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_prompt,
                response_mime_type="application/json",
                response_schema=response_schema,
                temperature=0.1,
            ),
        )
        raw_text = (response.text or "").strip()
        if not raw_text:
            raise RuntimeError("Gemini API returned an empty response payload.")
        return response_schema.model_validate_json(raw_text)

    def embed_text(self, text: str) -> list[float]:
        client = self._get_client()
        result = client.models.embed_content(
            model=self.settings.embedding_model,
            contents=text[:8000],
            config=types.EmbedContentConfig(
                output_dimensionality=self.settings.embedding_dimensions,
            ),
        )
        embeddings: Any = getattr(result, "embeddings", None) or []
        if not embeddings:
            return []
        values = getattr(embeddings[0], "values", None) or []
        return [float(v) for v in values]
