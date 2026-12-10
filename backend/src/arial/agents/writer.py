"""GeminiWriter: live-mode AG-03 (and AG-04 in F3) over the facts payload only.

Schema-validated, retried once (03 section 6, rule 1). The fact check runs afterwards in the
application layer, whatever the model returns.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Protocol

from pydantic import BaseModel, Field, ValidationError

from arial.agents.schemas import AgentFailed
from arial.application.ports import LLMResponse, WrittenBrief, WrittenOutreach
from arial.domain.brief import BriefPoint, Facts

PROMPTS = Path(__file__).resolve().parent / "prompts"
BRIEF_PROMPT_VERSION = "ag03-brief-v1"
OUTREACH_PROMPT_VERSION = "ag04-outreach-v1"


class _Point(BaseModel):
    text: str = Field(min_length=1, max_length=600)
    fact_keys: list[str] = Field(min_length=1)


class LoanBriefOut(BaseModel):
    points: list[_Point] = Field(min_length=1, max_length=12)


class OutreachOut(BaseModel):
    subject: str = Field(min_length=1, max_length=200)
    body: str = Field(min_length=1, max_length=4000)


class TextModel(Protocol):
    def generate_json(
        self, *, prompt_version: str, prompt: str, response_schema: dict[str, Any]
    ) -> LLMResponse:
        """One text-only structured call."""


class GeminiWriter:
    def __init__(self, model: TextModel) -> None:
        self._model = model

    def brief(self, facts: Facts) -> WrittenBrief:
        template = (PROMPTS / f"{BRIEF_PROMPT_VERSION}.md").read_text(encoding="utf-8")
        lines = [f"{k}: {f['label']} = {f['value']}" for k, f in facts.for_model().items()]
        prompt = template + "\n".join(lines) + f"\n\nAs-of date: {facts.as_of}\n"
        last = ""
        for _ in range(2):
            try:
                response = self._model.generate_json(
                    prompt_version=BRIEF_PROMPT_VERSION,
                    prompt=prompt,
                    response_schema=LoanBriefOut.model_json_schema(),
                )
                out = LoanBriefOut.model_validate(response.payload)
            except (OSError, ValueError, ValidationError, json.JSONDecodeError) as exc:
                last = str(exc)[:200]
                continue
            return WrittenBrief(
                points=[BriefPoint(p.text, tuple(p.fact_keys)) for p in out.points],
                model_id=response.model_id,
                model_version=response.model_version,
                prompt_version=BRIEF_PROMPT_VERSION,
            )
        raise AgentFailed(f"AG-03 failed twice: {last}")

    def outreach(self, facts: Facts, rule: str | None) -> WrittenOutreach:
        template = (PROMPTS / f"{OUTREACH_PROMPT_VERSION}.md").read_text(encoding="utf-8")
        lines = [f"{k}: {f['label']} = {f['value']}" for k, f in facts.for_model().items()]
        prompt = (
            template
            + f"Alert rule: {rule or 'none (general message)'}\n\n"
            + "\n".join(lines)
            + "\n"
        )
        last = ""
        for _ in range(2):
            try:
                response = self._model.generate_json(
                    prompt_version=OUTREACH_PROMPT_VERSION,
                    prompt=prompt,
                    response_schema=OutreachOut.model_json_schema(),
                )
                out = OutreachOut.model_validate(response.payload)
            except (OSError, ValueError, ValidationError, json.JSONDecodeError) as exc:
                last = str(exc)[:200]
                continue
            return WrittenOutreach(
                subject=out.subject,
                body=out.body,
                model_id=response.model_id,
                model_version=response.model_version,
                prompt_version=OUTREACH_PROMPT_VERSION,
            )
        raise AgentFailed(f"AG-04 failed twice: {last}")
