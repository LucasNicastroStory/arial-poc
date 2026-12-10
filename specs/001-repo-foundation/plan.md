# Implementation Plan: F0 Repository Foundation

**Branch**: `001-repo-foundation` | **Date**: 2026-12-10 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-repo-foundation/spec.md`

## Summary

Stand up the monorepo that F1 to F4 build on. One command (`make demo`) builds and starts four
containers (Postgres 16, a FastAPI service, an nginx-served React shell and Mailpit), applies
Alembic migrations, loads the five seed users and prints the addresses to open. The shell shows
component health and the configured as-of date. A Jinja2 and WeasyPrint generator renders the 94
synthetic PDFs for the sixteen seed loans and verifies every recorded source text against the
generated text. GitHub Actions, pre-commit and Dependabot enforce the gates in 05. Seed data and
recorded agent outputs are copied from `docs/spec-inputs/fixtures/`, and a check keeps the two in
step. Decisions and alternatives are in [research.md](./research.md).

## Technical Context

**Language/Version**: Python 3.12 (backend, tools), TypeScript 5 strict (frontend), Node 22 LTS

**Primary Dependencies**: FastAPI, Pydantic v2 and pydantic-settings, SQLAlchemy 2.0, Alembic,
psycopg 3, structlog, Jinja2, WeasyPrint, pdfplumber (tests and checks), React 19, Vite,
TanStack Query, React Router

**Storage**: PostgreSQL 16 (Compose service `db`); generated PDFs committed under `seed/pdf/`

**Testing**: pytest with coverage, Hypothesis (from F2), Vitest, Playwright (end to end, from F1),
import-linter

**Target Platform**: Docker Compose on macOS, Linux, and Windows through WSL2; GitHub Actions on
ubuntu-latest

**Project Type**: Web application (backend service and frontend web app) in one monorepo

**Performance Goals**: Cold `make demo` under 10 minutes on a typical laptop, warm start under
2 minutes (SC-001); full CI under 15 minutes (SC-003)

**Constraints**: No live model calls in tests; containers run as non-root; base images pinned;
mail only to the local catcher in demo and development; synthetic data only

**Scale/Scope**: 16 seed loans, 94 PDFs, 5 users; four containers

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-checked after Phase 1 design.*

| Principle | Applies to F0? | How the plan complies | Result |
|---|---|---|---|
| I. People decide, agents prepare | No | F0 has no actions or agents | Pass (N/A) |
| II. Deterministic numbers | Partly | No figures in F0. Seed money values stay strings in JSON and are never parsed to float by the generator | Pass |
| III. Time is an input | Yes | As-of date read from `ARIAL_AS_OF_DATE` through a `Clock` port; the domain package has no clock calls; import-linter contract added now | Pass |
| IV. Everything is traceable | Partly | Recorded outputs carry page and source text; the generator proves them. Audit log itself is F1 | Pass |
| V. Uncertainty is surfaced | No | Nothing extracted in F0 | Pass (N/A) |
| VI. Generated text checked against facts | No | No drafted text in F0 | Pass (N/A) |
| VII. Synthetic data and safe outputs | Yes | Synthetic footer on every page; `00-` tax ID check in CI; service refuses a non-local mail host in demo and dev | Pass |
| VIII. Integration through ports | Yes | `Clock` and `Mailer` ports defined now with config-driven adapters; Mailpit only behind `Mailer` | Pass |
| IX. Least privilege | Yes | `.env` git-ignored, `.env.example` committed, gitleaks in pre-commit and CI, non-root containers | Pass |
| Delivery scope | Yes | Only F0 scope; no business screens | Pass |
| Workflow and quality gates | Yes | `make demo`, CI on every PR, branch protection documented, ADRs 001 to 009 | Pass |

**Post-design re-check**: Pass. Two deliberate deviations from the spec pack's prose are recorded
under Complexity Tracking; neither breaks a principle.

## Project Structure

### Documentation (this feature)

```text
specs/001-repo-foundation/
├── plan.md              # This file
├── research.md          # Phase 0 decisions
├── data-model.md        # Phase 1: users table and seed file entities
├── quickstart.md        # Phase 1: validation guide
├── contracts/
│   ├── api-f0.openapi.yaml          # /health and /system/as-of
│   ├── seed-loan.schema.json        # seed/loans/<key>.json
│   ├── ledger.schema.json           # seed/ledger/<loan_number>.json
│   ├── recorded-output.schema.json  # seed/llm-recordings/<key>/<DOC>.json
│   └── make-targets.md              # command-line contract for the Makefile
├── checklists/requirements.md
└── tasks.md             # Phase 2 output (/speckit-tasks)
```

### Source Code (repository root)

```text
arial-poc/
├── README.md, CONTRIBUTING.md, CHANGELOG.md, NOTICE, Makefile, docker-compose.yml, .env.example
├── .editorconfig, .gitignore, .pre-commit-config.yaml, .gitleaks.toml
├── .github/
│   ├── workflows/ci.yml, e2e.yml, codeql.yml
│   ├── dependabot.yml, CODEOWNERS, pull_request_template.md
│   └── ISSUE_TEMPLATE/bug.yml, task.yml
├── docs/
│   ├── spec-inputs/                  # unchanged spec pack v2.1
│   ├── adr/0001-monorepo.md … 0009-gemini-adk-recorded.md
│   ├── architecture.md
│   └── demo-runbook.md
├── backend/
│   ├── pyproject.toml, uv.lock, alembic.ini, Dockerfile, .importlinter
│   ├── migrations/versions/0001_users.py
│   ├── src/arial/
│   │   ├── domain/__init__.py        # empty in F0; import-linter guards it
│   │   ├── application/ports.py      # Clock, Mailer protocols
│   │   ├── adapters/clock/configured.py, mailer/smtp.py, db/session.py, db/models.py
│   │   ├── api/main.py, api/routes/health.py, api/routes/system.py
│   │   ├── seed/__main__.py          # idempotent seed loader (users in F0)
│   │   └── config.py                 # pydantic-settings, mail-host guard
│   └── tests/unit/, tests/integration/, tests/contract/, tests/conftest.py
├── frontend/
│   ├── package.json, pnpm-lock.yaml, vite.config.ts, tsconfig.json, Dockerfile, nginx.conf
│   ├── src/app/App.tsx, src/app/HealthPanel.tsx, src/api/client.ts, src/lib/
│   └── src/app/App.test.tsx
├── seed/
│   ├── users.json, lender.json, activity.json, default_cases.json
│   ├── loans/A.json … P.json, ledger/<loan_number>.json
│   ├── llm-recordings/<key>/<DOC_TYPE>.json
│   └── pdf/<key>/<filename>.pdf      # generated, committed
└── tools/
    ├── generate_documents.py, templates/<doc_type>.html.j2, templates/base.css
    ├── sync_seed.py                  # copy fixtures → seed and check for drift
    └── check_synthetic.py            # 00- tax IDs, .example emails
```

**Structure Decision**: Web application layout from 05 section 2 (`backend/`, `frontend/`, `seed/`,
`tools/`, `docs/`). The backend uses the ports-and-adapters packages from 03 section 4 from the
start, even though most are empty in F0, so the import-linter contract applies from the first
commit.

## Design Notes

- **Start sequence**: `make demo` checks that Docker is running, runs
  `docker compose up -d --build --wait`, and the `api` container's entrypoint runs
  `alembic upgrade head` and `python -m arial.seed` before starting uvicorn. Compose health checks
  gate `--wait`. It then prints `http://localhost:8080` (web) and `http://localhost:8025` (Mailpit).
- **Health**: `GET /api/v1/health` returns database status (`SELECT 1`), mail catcher status
  (Mailpit `/readyz`), the service version and the as-of date. The shell page adds its own web
  status and renders all four. See [contracts/api-f0.openapi.yaml](./contracts/api-f0.openapi.yaml).
- **Mail host guard**: `config.py` refuses `ARIAL_ENV` of `demo` or `dev` unless `SMTP_HOST` is
  `mailpit`, `localhost` or `127.0.0.1` (FR-013).
- **Seed sync**: `tools/sync_seed.py` copies `docs/spec-inputs/fixtures/seed` and
  `fixtures/recorded-agent-outputs` into `seed/`. CI runs it with `--check` and fails on drift.
- **Generator**: one Jinja2 template per document type renders each field's recorded `source_text`
  on its recorded page, with the synthetic footer, and WeasyPrint writes the PDF with fixed
  metadata. pdfplumber then re-reads every PDF and asserts each source text is on its page
  (FR-008). Loan C's small-print grace clause uses a smaller type style; the text is identical.
- **Ports**: `Clock.today()` returns the configured as-of date. `Mailer.send()` is defined now and
  used from F3.
- **Tests in F0**: config and mail guard (unit), health and as-of endpoints against Postgres
  (integration), seed idempotency (integration), seed file schemas (contract), generator self-check
  (integration), shell rendering (Vitest).

## Complexity Tracking

| Deviation from spec pack prose | Why | Simpler alternative rejected because |
|---|---|---|
| 03 section 2 names PyMuPDF for page rendering and text location; the plan uses pdfplumber (MIT) for text and pypdfium2 (Apache-2.0/BSD) for page images | PyMuPDF is AGPL-3.0. AGPL obligations on code handed to a bank are a legal risk | Keeping PyMuPDF would need a commercial licence or legal sign-off |
| 03 section 2 says React 18; the plan uses React 19 | React 19 has been the stable line since December 2024, and nothing in the design depends on 18 | Pinning to an older major adds upgrade work for the client |
