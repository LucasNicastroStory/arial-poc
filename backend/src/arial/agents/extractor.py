"""AG-02 Extractor (FR-105). Field lists per type come from 02 section 10.2."""

from __future__ import annotations

from importlib.resources import files

from arial.agents.field_specs import FIELD_SPECS
from arial.agents.runner import AgentOutput, run_agent
from arial.agents.schemas import AgentFailed, Extraction
from arial.application.ports import LLM

AGENT_ID = "AG-02"
PROMPT_VERSION = "ag02-extract-v1"
TEMPLATE = (files("arial.agents") / "prompts" / f"{PROMPT_VERSION}.md").read_text(encoding="utf-8")


def prompt_for(doc_type: str) -> str:
    field_list = "\n".join(f"- {s.key}, {s.label}, {s.value_type}" for s in FIELD_SPECS[doc_type])
    return TEMPLATE.replace("{doc_type}", doc_type).replace("{field_list}", field_list)


def extract(llm: LLM, pdf: bytes, doc_type: str) -> AgentOutput[Extraction]:
    if doc_type not in FIELD_SPECS:
        raise AgentFailed(f"No field list for {doc_type}")
    out = run_agent(
        llm,
        agent_id=AGENT_ID,
        prompt_version=PROMPT_VERSION,
        prompt=prompt_for(doc_type),
        pdf=pdf,
        schema=Extraction,
    )
    allowed = {s.key for s in FIELD_SPECS[doc_type]}
    kept = [f for f in out.value.fields if f.key in allowed]
    return AgentOutput(Extraction(fields=kept), out.run, out.source)
