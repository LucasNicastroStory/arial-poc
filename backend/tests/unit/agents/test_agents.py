"""Agent schemas, retry-once, and RecordedLLM lookup (FR-103, FR-105, Constitution IV)."""

from __future__ import annotations

import json
from typing import Any

import pytest

from arial.adapters.llm.recorded import RecordedLLM
from arial.agents import classifier, extractor
from arial.agents.field_specs import FIELD_SPECS
from arial.agents.schemas import AgentFailed, Classification, Extraction
from arial.application.ports import LLMResponse, NoRecording
from tests.fixtures_support import KEYS, SEED


@pytest.fixture(scope="module")
def recorded() -> RecordedLLM:
    return RecordedLLM(SEED)


def test_every_recording_validates() -> None:
    for path in sorted((SEED / "llm-recordings").glob("*/*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        Classification.model_validate(data["ag01_classification"])
        Extraction.model_validate(data["ag02_extraction"])


def test_recorded_finds_all_94_documents(recorded: RecordedLLM) -> None:
    assert len(recorded) == 94 * 2
    count = 0
    for key in KEYS:
        for path in sorted((SEED / "llm-recordings" / key).glob("*.json")):
            data = json.loads(path.read_text(encoding="utf-8"))
            pdf = (SEED / "pdf" / key / data["file"]["filename"]).read_bytes()
            c = classifier.classify(recorded, pdf)
            assert c.value.doc_type == path.stem
            assert (c.run.model_id, c.run.model_version) == ("recorded", "recorded")
            assert c.run.prompt_version == "ag01-classify-v1"
            e = extractor.extract(recorded, pdf, path.stem)
            assert [f.key for f in e.value.fields] == [s.key for s in FIELD_SPECS[path.stem]]
            assert e.source.endswith("#ag02_extraction")
            count += 1
    assert count == 94


def test_unknown_file_has_no_recording(recorded: RecordedLLM) -> None:
    with pytest.raises(NoRecording, match="No recorded output"):
        classifier.classify(recorded, b"%PDF-1.7 something else")


class FlakyLLM:
    def __init__(self, answers: list[dict[str, Any]]) -> None:
        self.answers = answers
        self.calls = 0

    def generate(self, **_: Any) -> LLMResponse:
        self.calls += 1
        return LLMResponse(self.answers.pop(0), "fake-model", "fake-1", "live")


GOOD = {"doc_type": "GUARANTY", "confidence": 0.95, "rationale": "Title block."}
BAD = {"doc_type": "NOT_A_TYPE", "confidence": 2}


def test_invalid_output_is_retried_once() -> None:
    llm = FlakyLLM([BAD, GOOD])
    out = classifier.classify(llm, b"%PDF")
    assert out.value.doc_type == "GUARANTY" and llm.calls == 2
    assert out.run.model_version == "fake-1"


def test_second_invalid_output_fails_visibly() -> None:
    llm = FlakyLLM([BAD, BAD])
    with pytest.raises(AgentFailed, match="AG-01 failed twice"):
        classifier.classify(llm, b"%PDF")


def test_extractor_prompt_lists_fields_and_drops_unknown_keys() -> None:
    prompt = extractor.prompt_for("CLOSING_STATEMENT")
    assert "amount_disbursed, Amount disbursed, money" in prompt
    answer = {
        "fields": [
            {
                "key": "funding_date",
                "label": "Funding date",
                "type": "date",
                "value": "2022-02-15",
                "confidence": 0.95,
                "page": 1,
                "source_text": "Funding date: February 15, 2022",
            },
            {
                "key": "made_up",
                "label": "X",
                "type": "text",
                "value": "x",
                "confidence": 1,
                "page": 1,
                "source_text": "x",
            },
        ]
    }
    out = extractor.extract(FlakyLLM([answer]), b"%PDF", "CLOSING_STATEMENT")
    assert [f.key for f in out.value.fields] == ["funding_date"]
