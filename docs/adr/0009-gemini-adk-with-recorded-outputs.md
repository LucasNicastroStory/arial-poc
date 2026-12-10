# ADR-009: Gemini through ADK, with recorded outputs for tests and the demo

- Status: Accepted
- Date: 2026-12-10
- Deciders: ARIAL POC team

## Context and problem

Classification and extraction need a capable multimodal model. Tests and the live demo must not depend on network access, model availability or credentials, and must give the same result every time.

## Options considered

- Always call the live model
- Recorded outputs by default, live model optional

## Decision

Agents use Google's Agent Development Kit with Gemini on Vertex AI. `ARIAL_LLM_MODE=recorded` (the default) replays stored outputs from `seed/llm-recordings/`; `live` calls the model when credentials are present. Tests always use recorded mode, and a test fixture fails any attempt to reach a model host.

## Consequences

- The demo works offline and gives the same answers every run.
- Recorded outputs are versioned with their prompt version, so a prompt change means new recordings.
- Live mode needs separate evaluation before any production use.
