# ARIAL architecture (living document)

This is the current state of the system, kept in step with the code. The full target design is
in [spec-inputs/03-architecture.md](spec-inputs/03-architecture.md); decisions are recorded in
[adr/](adr/). Last updated for **F0 Repository foundation** (2026-12-10).

## Shape

Ports and adapters around a deterministic domain core (ADR-002):

- **Domain core** (`backend/src/arial/domain/`): pure functions for every figure. No framework,
  database, network or clock access. Empty in F0; F2 adds schedules, payments, delinquency and
  payoff.
- **Application layer** (`application/`): use cases and the ports they depend on. F0 defines the
  `Clock` and `Mailer` ports.
- **Agents** (`agents/`): text-only model work (classify, extract, draft). Arrive in F1.
- **Adapters** (`adapters/`): Postgres, the configured clock, SMTP to Mailpit, health probes.
- **API** (`api/`): FastAPI under `/api/v1`. The composition root (`api/deps.py`) is the only
  place adapters are wired to ports.

import-linter enforces two contracts in CI: the domain imports nothing outside itself, and layers
depend downwards only (`api` → `application` → `domain`).

## Running system (F0)

```mermaid
flowchart LR
    B["Browser"] -->|":8080"| WEB["web<br/>nginx (non-root)<br/>React build"]
    WEB -->|"/api/*"| API["api<br/>FastAPI + uvicorn<br/>(uid 10001)"]
    API -->|"SQL"| DB[("db<br/>PostgreSQL 16<br/>volume db-data")]
    API -->|"SMTP :1025 (F3)"| MAIL["mailpit<br/>mail catcher"]
    API -.->|"GET /readyz"| MAIL
    B -->|":8025"| MAIL
```

| Service | Image | Port on your machine | Health check |
|---|---|---|---|
| `web` | `nginxinc/nginx-unprivileged:1.27-alpine` (pinned) with the Vite build | 8080 | `GET /healthz` |
| `api` | `python:3.12-slim` (pinned) with WeasyPrint libraries | 127.0.0.1:8000 | `GET /api/v1/health` |
| `db` | `postgres:16-alpine` (pinned) | 127.0.0.1:55432 | `pg_isready` |
| `mailpit` | `axllent/mailpit:v1.21` (pinned) | 127.0.0.1:8025 (UI), 127.0.0.1:1025 (SMTP) | `mailpit readyz` |

Every service process runs as a non-root user (`make container-users`).

### Start-up

`make demo` runs `docker compose up -d --build --wait`. The API container's entrypoint applies
migrations (`alembic upgrade head`), loads seed data (`python -m arial.seed`, idempotent) and then
starts uvicorn. Compose waits for every health check before `make demo` prints the addresses.

### Configuration

All settings come from environment variables (`.env.example` documents each one) through
`arial.config.Settings`. Invalid values stop the API at start-up. In `demo` and `dev`, a mail host
other than Mailpit or localhost is refused (ADR-007).

## API (F0)

| Endpoint | Returns |
|---|---|
| `GET /api/v1/health` | `status` (`ok` or `degraded`), database and mail `up`/`down`, version, as-of date. Always 200 while the API runs. |
| `GET /api/v1/system/as-of` | The configured as-of date |
| `GET /api/v1/users` | The seed users, for the shell page |
| `GET /api/v1/docs` | Interactive OpenAPI documentation (`make docs` exports `docs/openapi.json`) |

Contract: [specs/001-repo-foundation/contracts/api-f0.openapi.yaml](../specs/001-repo-foundation/contracts/api-f0.openapi.yaml).

## Data (F0)

One table, `users` (migration `0001_users`), with check constraints that the role is one of the
five known roles and the email ends in `.example`.

Seed inputs are copied from `docs/spec-inputs/fixtures/` into `seed/` by `tools/sync_seed.py`; CI
fails if they drift. `tools/generate_documents.py` renders the 94 synthetic loan PDFs in
`seed/pdf/` from `seed/loans/` and `seed/llm-recordings/`, then reads every PDF back and fails if
any recorded source text is not on its recorded page. Output is byte-for-byte repeatable when run
through `make generate`.

## Differences from 03-architecture.md

| Topic | 03 says | Now | Why |
|---|---|---|---|
| PDF text and page rendering | PyMuPDF | pdfplumber and pypdfium2 | AGPL licence (ADR-010) |
| React | 18 | 19 | Current stable; no API the spec relies on changed |
| Users endpoint | Not listed for F0 | `GET /api/v1/users` | The F0 shell page lists the seed users |
| `tools/reset_demo.py` | Listed in 05 section 2 | `make reset` | Compose already does it in one command |
