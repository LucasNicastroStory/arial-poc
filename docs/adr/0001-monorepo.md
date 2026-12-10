# ADR-001: Monorepo for backend, frontend, seed data and specs

- Status: Accepted
- Date: 2026-12-10
- Deciders: ARIAL POC team

## Context and problem

ARIAL is a proof of concept that is handed to the client as a single artifact (Constitution Article 10). The backend, web app, seed data, generated documents, specs and docs change together, and the demo must start from one checkout with one command.

## Options considered

- One repository with several repositories (backend, frontend, data)
- One repository (monorepo)

## Decision

One repository. Backend in `backend/`, web app in `frontend/`, seed data in `seed/`, Spec Kit output in `specs/`, the original inputs in `docs/spec-inputs/`, and tools in `tools/`.

## Consequences

- A single pull request can change an API and the screen that uses it, so the two cannot drift apart.
- CI runs every check on every change. Path filters can be added later if runs get slow.
- Handover is one clone and one `make demo`.
