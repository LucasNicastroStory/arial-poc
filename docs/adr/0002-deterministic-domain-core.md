# ADR-002: Deterministic domain core; agents handle text only

- Status: Accepted
- Date: 2026-12-10
- Deciders: ARIAL POC team

## Context and problem

Loan figures (schedules, payment application, delinquency, payoff, journey stages, alerts) must be exact and repeatable, and a bank must be able to trace each number to a rule. Language models are useful for reading documents and drafting text, but they are not deterministic.

## Options considered

- Let agents compute figures and decide actions
- Pure domain functions compute every figure; agents only classify, extract and draft text

## Decision

All figures and state come from pure Python functions in `backend/src/arial/domain/`, with no framework, database, network or clock access. import-linter enforces this in CI. Agents (from F1) classify documents, extract fields with a confidence and a source reference, and draft text. They never calculate, send or change loan state. Computed state is derived on read from stored inputs.

## Consequences

- The same inputs always give the same figures, so golden tests against `fixtures/expected_schedule_loan_*.csv` are possible.
- Drafted text must be fact-checked against the computed facts before a person sends it (BR-305).
- A new rule is code with a test, not a prompt change.
