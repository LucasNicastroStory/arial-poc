"""GeminiLLM with a fake client: request shape and response handling (research R2)."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from arial.adapters.llm.gemini import ConfigurationError, GeminiLLM
from arial.agents import classifier


class FakeModels:
    def __init__(self, text: str) -> None:
        self.text = text
        self.calls: list[dict[str, Any]] = []

    def generate_content(self, *, model: str, contents: Any, config: Any) -> Any:
        self.calls.append({"model": model, "contents": contents, "config": config})
        return SimpleNamespace(text=self.text, model_version="gemini-2.5-pro-002")


def test_sends_pdf_inline_with_schema_and_temperature_zero() -> None:
    models = FakeModels(
        '{"doc_type": "PROMISSORY_NOTE", "confidence": 0.97, "rationale": "Title."}'
    )
    llm = GeminiLLM("gemini-2.5-pro", client=SimpleNamespace(models=models))
    out = classifier.classify(llm, b"%PDF-1.7 fake")
    assert out.value.doc_type == "PROMISSORY_NOTE"
    assert (out.run.model_id, out.run.model_version) == ("gemini-2.5-pro", "gemini-2.5-pro-002")
    call = models.calls[0]
    assert call["model"] == "gemini-2.5-pro"
    part = call["contents"][0]
    assert part.inline_data.mime_type == "application/pdf"
    assert call["config"].temperature == 0
    assert call["config"].response_json_schema["title"] == "Classification"


def test_non_json_answer_is_retried_then_fails() -> None:
    llm = GeminiLLM("m", client=SimpleNamespace(models=FakeModels("not json")))
    with pytest.raises(Exception, match="failed twice"):
        classifier.classify(llm, b"%PDF")


def test_refuses_to_start_without_credentials(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GOOGLE_CLOUD_PROJECT", raising=False)
    with pytest.raises(ConfigurationError, match="ARIAL_LLM_MODE=recorded"):
        GeminiLLM("gemini-2.5-pro")
