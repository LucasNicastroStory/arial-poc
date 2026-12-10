"""AG-01 Classifier (FR-103)."""

from __future__ import annotations

from importlib.resources import files

from arial.agents.runner import AgentOutput, run_agent
from arial.agents.schemas import Classification
from arial.application.ports import LLM

AGENT_ID = "AG-01"
PROMPT_VERSION = "ag01-classify-v1"
PROMPT = (files("arial.agents") / "prompts" / f"{PROMPT_VERSION}.md").read_text(encoding="utf-8")


def classify(llm: LLM, pdf: bytes) -> AgentOutput[Classification]:
    return run_agent(
        llm,
        agent_id=AGENT_ID,
        prompt_version=PROMPT_VERSION,
        prompt=PROMPT,
        pdf=pdf,
        schema=Classification,
    )
