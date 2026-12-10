"""RecordedLLM: replays stored agent outputs (contracts/recorded-llm.md, research R1)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from arial.application.ports import LLMResponse, NoRecording

SECTIONS = ("ag01_classification", "ag02_extraction")


class RecordedLLM:
    model_id = "recorded"

    def __init__(self, seed_dir: Path) -> None:
        self._index: dict[tuple[str, str], tuple[dict[str, Any], str]] = {}
        for rec in sorted((seed_dir / "llm-recordings").glob("*/*.json")):
            data = json.loads(rec.read_text(encoding="utf-8"))
            pdf = seed_dir / "pdf" / rec.parent.name / data["file"]["filename"]
            if not pdf.is_file():
                continue
            sha = hashlib.sha256(pdf.read_bytes()).hexdigest()
            relative = f"llm-recordings/{rec.parent.name}/{rec.name}"
            for section in SECTIONS:
                payload = data[section]
                self._index[(payload["prompt_version"], sha)] = (payload, f"{relative}#{section}")

    def __len__(self) -> int:
        return len(self._index)

    def generate(
        self, *, prompt_version: str, prompt: str, pdf: bytes, response_schema: dict[str, Any]
    ) -> LLMResponse:
        sha = hashlib.sha256(pdf).hexdigest()
        found = self._index.get((prompt_version, sha))
        if found is None:
            raise NoRecording("No recorded output for this file in recorded mode")
        payload, source = found
        return LLMResponse(
            payload=json.loads(json.dumps(payload)),
            model_id=self.model_id,
            model_version="recorded",
            source=source,
        )
