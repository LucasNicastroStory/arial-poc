"""Agent output schemas and the retry-once rule (03 section 6)."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

DocTypeName = Literal[
    "PROMISSORY_NOTE",
    "LOAN_AGREEMENT",
    "LOAN_APPLICATION",
    "GUARANTY",
    "SECURITY_AGREEMENT",
    "INSURANCE_CERTIFICATE",
    "CLOSING_STATEMENT",
    "OTHER",
]


class Classification(BaseModel):
    model_config = ConfigDict(extra="ignore")

    doc_type: DocTypeName
    confidence: float = Field(ge=0, le=1)
    rationale: str


class ExtractedFieldOut(BaseModel):
    model_config = ConfigDict(extra="ignore")

    key: str
    label: str
    type: Literal["text", "date", "money", "pct", "int", "bool"]
    value: str
    confidence: float = Field(ge=0, le=1)
    page: int = Field(ge=1)
    source_text: str = Field(min_length=1)


class Extraction(BaseModel):
    model_config = ConfigDict(extra="ignore")

    fields: list[ExtractedFieldOut]


class AgentFailed(RuntimeError):
    """The agent's output failed validation twice, or the model could not be reached."""


__all__ = [
    "AgentFailed",
    "Classification",
    "ExtractedFieldOut",
    "Extraction",
    "ValidationError",
]
