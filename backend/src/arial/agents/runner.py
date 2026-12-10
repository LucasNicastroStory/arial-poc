"""Runs one agent call: prompt, model, schema validation, retry once (03 section 6, rule 1)."""

from __future__ import annotations

from dataclasses import dataclass

from pydantic import BaseModel, ValidationError

from arial.agents.schemas import AgentFailed
from arial.application.audit import AgentRun
from arial.application.ports import LLM, NoRecording


@dataclass(frozen=True)
class AgentOutput[M: BaseModel]:
    value: M
    run: AgentRun
    source: str


def run_agent[M: BaseModel](
    llm: LLM,
    *,
    agent_id: str,
    prompt_version: str,
    prompt: str,
    pdf: bytes,
    schema: type[M],
) -> AgentOutput[M]:
    last_error = ""
    for _attempt in range(2):
        try:
            response = llm.generate(
                prompt_version=prompt_version,
                prompt=prompt,
                pdf=pdf,
                response_schema=schema.model_json_schema(),
            )
        except NoRecording:
            raise
        except (OSError, ValueError) as exc:
            last_error = str(exc)
            continue
        try:
            value = schema.model_validate(response.payload)
        except ValidationError as exc:
            last_error = f"output did not match the schema: {exc.error_count()} errors"
            continue
        run = AgentRun(agent_id, response.model_id, response.model_version, prompt_version)
        return AgentOutput(value, run, response.source)
    raise AgentFailed(f"{agent_id} failed twice: {last_error}")
