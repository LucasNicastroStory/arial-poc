"""GeminiLLM: live mode through the google-genai SDK (ADR-011, research R2).

Used only when ARIAL_LLM_MODE=live. Never used by tests against the real service.
"""

from __future__ import annotations

import json
import os
from typing import Any, Protocol

from arial.application.ports import LLMResponse


class ConfigurationError(RuntimeError):
    pass


class _Models(Protocol):
    def generate_content(self, *, model: str, contents: Any, config: Any) -> Any:
        """Call the model (google-genai `Client.models.generate_content`)."""


class _Client(Protocol):
    @property
    def models(self) -> _Models:
        """The models service of a google-genai client."""


class GeminiLLM:
    def __init__(self, model: str, client: _Client | None = None) -> None:
        self._model = model
        if client is None:
            if not os.environ.get("GOOGLE_CLOUD_PROJECT"):
                raise ConfigurationError(
                    "Live mode needs GOOGLE_CLOUD_PROJECT and Google Cloud credentials. "
                    "Set ARIAL_LLM_MODE=recorded to use the recorded outputs."
                )
            from google import genai

            client = genai.Client(
                vertexai=True,
                project=os.environ["GOOGLE_CLOUD_PROJECT"],
                location=os.environ.get("GOOGLE_CLOUD_LOCATION", "us-central1"),
            )
        self._client = client

    def generate(
        self, *, prompt_version: str, prompt: str, pdf: bytes, response_schema: dict[str, Any]
    ) -> LLMResponse:
        from google.genai import types

        contents: list[Any] = [types.Part.from_bytes(data=pdf, mime_type="application/pdf"), prompt]
        return self._call(contents, prompt_version, response_schema)

    def generate_json(
        self, *, prompt_version: str, prompt: str, response_schema: dict[str, Any]
    ) -> LLMResponse:
        """A text-only structured call (AG-03 brief, AG-04 outreach)."""
        return self._call([prompt], prompt_version, response_schema)

    def _call(
        self, contents: list[Any], prompt_version: str, response_schema: dict[str, Any]
    ) -> LLMResponse:
        from google.genai import types

        response = self._client.models.generate_content(
            model=self._model,
            contents=contents,
            config=types.GenerateContentConfig(
                temperature=0,
                response_mime_type="application/json",
                response_json_schema=response_schema,
            ),
        )
        try:
            payload = json.loads(response.text or "")
        except json.JSONDecodeError as exc:
            raise ValueError("model did not return JSON") from exc
        if not isinstance(payload, dict):
            raise ValueError("model did not return a JSON object")
        payload.setdefault("prompt_version", prompt_version)
        return LLMResponse(
            payload=payload,
            model_id=self._model,
            model_version=str(getattr(response, "model_version", None) or self._model),
            source="live",
        )
