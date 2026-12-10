# Research: F0 Repository Foundation

Each decision resolves a technology choice left open by the spec. Sources: 03 sections 1, 2 and 10;
05 sections 2 to 10; constitution.

## R1. Container orchestration for the demo

- **Decision**: Docker Compose v2 with health checks on every service and `docker compose up --wait`.
- **Rationale**: 03 D5 and 05 section 8. `--wait` blocks until every health check passes, so
  `make demo` returns only when the system is usable (FR-002, SC-001).
- **Alternatives considered**: Running services natively (needs Postgres and Mailpit installed on
  the presenter's laptop; rejected for a non-developer presenter). Kubernetes kind (too heavy).

## R2. Backend runtime and packaging

- **Decision**: Python 3.12, uv with a committed `uv.lock`, FastAPI, Pydantic v2, pydantic-settings,
  structlog. Image based on `python:3.12-slim` pinned by digest, running as a non-root user.
- **Rationale**: 03 section 2 and 05 section 5.1. pydantic-settings gives fail-fast configuration
  (FR-014).
- **Alternatives considered**: Poetry (slower, and 05 names uv). Alpine base (WeasyPrint's Pango and
  Cairo dependencies are simpler on Debian slim).

## R3. Database and migrations

- **Decision**: PostgreSQL 16 (`postgres:16-alpine`, pinned by digest), SQLAlchemy 2.0 typed models,
  Alembic, psycopg 3. Tests run against a real Postgres (the Compose `db` on 127.0.0.1:55432
  locally, a service container in CI).
- **Rationale**: 03 D5 and 05 section 5.1; integration tests must hit the real engine (05 section 6).
- **Alternatives considered**: SQLite for tests (different NUMERIC and locking behaviour, rejected).
  testcontainers (adds a Docker-in-Docker need in CI, rejected).

## R4. Web app and serving

- **Decision**: React 19, TypeScript strict, Vite, TanStack Query, React Router, pnpm. The Compose
  `web` service builds static assets and serves them with `nginxinc/nginx-unprivileged`, proxying
  `/api` to the service.
- **Rationale**: 03 section 2. nginx-unprivileged satisfies the non-root rule (FR-016) and gives one
  origin, so no CORS setup is needed.
- **Alternatives considered**: Vite dev server in Compose (not production-like, slower).

## R5. Local mail catcher

- **Decision**: Mailpit (`axllent/mailpit`, pinned), SMTP on 1025, UI on 8025, readiness from its
  `/readyz` endpoint.
- **Rationale**: 03 D7. Its readiness endpoint feeds the health view (FR-004).
- **Alternatives considered**: MailHog (unmaintained).

## R6. PDF generation and verification

- **Decision**: Jinja2 HTML templates rendered by WeasyPrint for generation, with document metadata
  (creation and modification date) fixed to the loan's note date so output is stable. pdfplumber
  (MIT) for text extraction in the self-check and tests. pypdfium2 (Apache-2.0 or BSD-3-Clause)
  later in F1 for rendering page images in the source viewer.
- **Rationale**: 04 section 7 asks for HTML templates. 03 D8 already uses WeasyPrint for the notice,
  so one toolchain covers both. PyMuPDF, named in 03 section 2, is AGPL-3.0, which creates
  obligations for code handed to a bank; the permissive pair above does the same jobs.
- **Alternatives considered**: ReportLab (drops the HTML template approach). PyMuPDF (licence).

## R7. Continuous integration

- **Decision**: GitHub Actions. `ci.yml` runs on every pull request and push to `main` with the
  jobs in 05 section 7, plus a `seed-sync` job (`tools/sync_seed.py --check`) and a
  `synthetic-data` job (`tools/check_synthetic.py`). `e2e.yml` runs Playwright against Compose on
  `main` and on pull requests labelled `e2e`. `codeql.yml` for Python and TypeScript. Dependabot for
  pip, npm, GitHub Actions and Docker, weekly. Branch protection on `main` requires the `ci.yml`
  jobs and one review; settings are documented in CONTRIBUTING because they are set on GitHub, not
  in code.
- **Rationale**: 05 sections 4 and 7; FR-010, FR-017.
- **Alternatives considered**: None; 05 fixes GitHub Actions.

## R8. Pre-commit hooks

- **Decision**: pre-commit with ruff (lint and format), mypy on changed backend files, prettier,
  eslint, gitleaks, end-of-file-fixer, trailing-whitespace, check-added-large-files (excluding
  `seed/pdf/`), and a local hook that blocks `.env`.
- **Rationale**: 05 section 8; FR-012.

## R9. Windows support

- **Decision**: Support macOS and Linux natively, and Windows through WSL2 with Docker Desktop's WSL
  integration. The runbook gives the WSL2 steps.
- **Rationale**: `make` and the bash scripts are not native to Windows. WSL2 is the standard,
  supported route and avoids maintaining a second PowerShell copy of every command.
- **Alternatives considered**: A PowerShell `demo.ps1` (doubles maintenance; kept as a fallback if
  the presenter's laptop cannot run WSL2).

## R10. Configuration and secrets

- **Decision**: All configuration through environment variables read by pydantic-settings;
  `.env.example` lists every variable with safe demo defaults; `.env` is git-ignored and blocked by
  pre-commit; gitleaks scans in pre-commit and CI.
- **Rationale**: Constitution IX; FR-014.

## R11. Model access in F0

- **Decision**: No model client is called in F0. The `ARIAL_LLM_MODE` variable is defined now with
  `recorded` as the default, and recorded outputs are copied into `seed/llm-recordings/`.
- **Rationale**: Constitution workflow rule (no live model in tests); FR-011. No Gemini credentials
  are available yet.
