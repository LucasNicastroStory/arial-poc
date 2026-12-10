# ADR-011: Gemini through the google-genai SDK for single-call agents

- Status: Accepted (refines ADR-009 for AG-01 and AG-02)
- Date: 2026-12-10
- Deciders: ARIAL POC team

## Context and problem

ADR-009 chose Gemini through Google's Agent Development Kit (ADK). In F1 the only agents are AG-01
(classify one PDF) and AG-02 (extract the fields of one PDF). Each is a single model call with a
fixed prompt, a response schema and no tools.

## Options considered

- ADK `LlmAgent` with an output schema
- The `google-genai` SDK directly, behind the same `LLM` port

## Decision

AG-01 and AG-02 call Gemini on Vertex AI through `google-genai`, with the PDF sent inline,
temperature 0 and the agent's response schema. Recorded mode (ADR-009) is unchanged and remains the
default. AG-03 and AG-04 may still adopt ADK in F2 and F3 if they need its features.

## Consequences

- A much smaller dependency tree for the same behaviour; the `LLM` port hides the choice, so a later
  switch to ADK changes one adapter.
- Live mode is built but cannot be verified without Google Cloud credentials; tests use a fake
  transport and recorded mode.
