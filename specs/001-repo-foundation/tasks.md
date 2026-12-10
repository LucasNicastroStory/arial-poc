---

description: "Task list for F0 Repository Foundation"
---

# Tasks: F0 Repository Foundation

**Input**: Design documents from `/specs/001-repo-foundation/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Required. The constitution requires an automated test for every `[POC]` requirement, so
each story has test tasks, written before the code they cover.

**Organization**: Tasks are grouped by user story so each can be built and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story the task belongs to (US1 to US4)

## Path Conventions

Web app layout: `backend/src/arial/`, `backend/tests/`, `frontend/src/`, `seed/`, `tools/`, `docs/`.

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project skeleton and tool configuration.

- [X] T001 Create root files `.editorconfig`, `.gitignore` (including `.env`, `.venv`, `node_modules`, `dist`), `NOTICE` (confidential, synthetic data) and `CHANGELOG.md` (Keep a Changelog, Unreleased section) at the repository root
- [X] T002 [P] Create the backend project with uv in `backend/pyproject.toml` and `backend/uv.lock`: Python 3.12; runtime dependencies FastAPI, uvicorn, pydantic-settings, SQLAlchemy 2.0, Alembic, psycopg 3, structlog, httpx, Jinja2, WeasyPrint; dev dependencies pytest, pytest-cov, mypy, ruff, import-linter, jsonschema, pdfplumber
- [X] T003 [P] Create the frontend project in `frontend/package.json`, `frontend/pnpm-lock.yaml`, `frontend/tsconfig.json` (strict) and `frontend/vite.config.ts`: React 19, Vite, TanStack Query, React Router, Vitest, Testing Library, ESLint (typescript-eslint, react-hooks, jsx-a11y), Prettier
- [X] T004 [P] Create `.env.example` listing `ARIAL_ENV`, `ARIAL_DEMO_MODE`, `ARIAL_AS_OF_DATE`, `ARIAL_LLM_MODE`, `ARIAL_LENDER_NAME`, `DATABASE_URL`, `ARIAL_TEST_DATABASE_URL`, `SMTP_HOST`, `SMTP_PORT`, `MAILPIT_URL` and the port variables, each with a safe demo default and a comment
- [X] T005 [P] Configure ruff (line length 100), mypy `--strict` and import-linter in `backend/pyproject.toml` and `backend/.importlinter`, with a contract that `arial.domain` imports nothing from `arial.application`, `arial.adapters`, `arial.agents` or `arial.api`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Configuration, ports, database baseline, containers and seed sync. All stories depend on this.

- [X] T006 Implement settings in `backend/src/arial/config.py` with pydantic-settings: fail fast on invalid values (FR-014), and refuse `ARIAL_ENV` of `demo` or `dev` unless `SMTP_HOST` is `mailpit`, `localhost` or `127.0.0.1` (FR-013)
- [X] T007 [P] Define `Clock` and `Mailer` protocols in `backend/src/arial/application/ports.py`, and `ConfiguredClock` reading `ARIAL_AS_OF_DATE` in `backend/src/arial/adapters/clock/configured.py` (FR-005)
- [X] T008 Implement the database session in `backend/src/arial/adapters/db/session.py` and the `User` model in `backend/src/arial/adapters/db/models.py` per data-model.md `users`, including the `users.role` allowed-values check and the `users.email` `.example` check
- [X] T009 Create the Alembic environment and migration `backend/migrations/versions/0001_users.py`, with the data-model.md `users.role` and `users.email` check constraints, plus `backend/alembic.ini`
- [X] T010 Create `backend/Dockerfile` (`python:3.12-slim` pinned by digest, WeasyPrint system libraries, non-root user) and `backend/docker-entrypoint.sh` that runs `alembic upgrade head`, then `python -m arial.seed`, then uvicorn (FR-016)
- [X] T011 [P] Create `frontend/Dockerfile` (pnpm build stage, then `nginxinc/nginx-unprivileged` pinned by digest) and `frontend/nginx.conf` that serves the build and proxies `/api` to the `api` service (FR-016)
- [X] T012 Create `docker-compose.yml` with services `db` (postgres:16-alpine pinned, volume, health check, 127.0.0.1:55432), `api` (health check on `/api/v1/health`), `web` and `mailpit` (pinned, health check on `/readyz`), with ports from `contracts/make-targets.md`
- [X] T013 Create `tools/sync_seed.py` that copies `docs/spec-inputs/fixtures/seed/*` to `seed/` and `docs/spec-inputs/fixtures/recorded-agent-outputs/*` to `seed/llm-recordings/`, with `--check` to fail on drift; run it and commit `seed/` (FR-006)
- [X] T014 [P] Create `backend/tests/conftest.py` with a Postgres fixture on `ARIAL_TEST_DATABASE_URL` (fresh schema per session via Alembic), and a socket guard that fails any test opening a connection to a model host (FR-011)

**Checkpoint**: Configuration, ports, migrations, containers and seed data exist.

---

## Phase 3: User Story 1 - Start the whole demo environment with one command (Priority: P1) 🎯 MVP

**Goal**: `make demo` on a clean checkout gives four healthy components, seeded users and a shell page.

**Independent Test**: Quickstart section 1, steps 1 to 6.

### Tests for User Story 1

- [X] T015 [P] [US1] Unit tests for the mail-host guard and invalid configuration in `backend/tests/unit/test_config.py` (FR-013, FR-014)
- [X] T016 [P] [US1] Integration tests for `GET /api/v1/health` (database up and down, mail up and down), `GET /api/v1/system/as-of` and `GET /api/v1/users`, checked against `contracts/api-f0.openapi.yaml`, in `backend/tests/integration/test_health.py` (FR-004, FR-005)
- [X] T017 [P] [US1] Integration test that seeding twice leaves exactly five users, in `backend/tests/integration/test_seed.py` (FR-006)

### Implementation for User Story 1

- [X] T018 [US1] Implement the idempotent seed loader for `seed/users.json` (upsert by `id`) in `backend/src/arial/seed/__main__.py` (FR-006)
- [X] T019 [US1] Implement the FastAPI app in `backend/src/arial/api/main.py` with `backend/src/arial/api/routes/health.py` (database `SELECT 1`, Mailpit `/readyz`, version, as-of) `backend/src/arial/api/routes/system.py` (FR-004, FR-005) and `backend/src/arial/api/routes/users.py` (read-only list of seed users for the shell page; added during implementation because the US1 independent test needs it and the contract lacked it)
- [X] T020 [P] [US1] Implement the shell page in `frontend/src/app/App.tsx` and `frontend/src/app/HealthPanel.tsx`, with a typed client in `frontend/src/api/client.ts` and a Vitest test in `frontend/src/app/App.test.tsx` covering all-up and one-down states and the seed user list (FR-004)
- [X] T021 [US1] Implement the `demo`, `stop`, `reset` and `seed` targets in `Makefile`, with the Docker-running check and the printed addresses from `contracts/make-targets.md` (FR-002, FR-003)
- [X] T022 [US1] Run quickstart section 1, steps 1 to 6, record cold and warm start times in `specs/001-repo-foundation/quickstart.md` (SC-001), and confirm every container runs as a non-root user; add a `container-users` check to `Makefile` that fails if any service's process runs as UID 0 (FR-016, analysis finding)

**Checkpoint**: The demo environment starts with one command and shows health.

---

## Phase 4: User Story 2 - Generate the synthetic loan document packages (Priority: P1)

**Goal**: 94 PDFs whose text matches every recorded source text, with the synthetic footer on every page.

**Independent Test**: Quickstart section 2, steps 1 to 3.

### Tests for User Story 2

- [X] T023 [P] [US2] Contract tests validating every file in `seed/loans/`, `seed/ledger/` and `seed/llm-recordings/` against `contracts/seed-loan.schema.json`, `contracts/ledger.schema.json` and `contracts/recorded-output.schema.json`, in `backend/tests/contract/test_seed_schemas.py`
- [X] T024 [P] [US2] Integration test that runs the generator into a temporary folder and asserts 94 files, footer on every page, every source text on its recorded page, and identical text across two runs, in `backend/tests/integration/test_generator.py` (FR-007, FR-008)

### Implementation for User Story 2

- [X] T025 [US2] Create `tools/templates/base.html.j2`, `tools/templates/base.css` and one template per document type (`promissory_note`, `loan_agreement`, `loan_application`, `guaranty`, `security_agreement`, `insurance_certificate`, `closing_statement`) that place each field's `source_text` on its recorded page, add the footer, and support a small-print style for forced-confidence fields
- [X] T026 [US2] Implement `tools/generate_documents.py`: read `seed/loans/` and `seed/llm-recordings/`, render with WeasyPrint with metadata fixed to the note date, write `seed/pdf/<key>/<filename>`, then re-read every PDF with pdfplumber and fail on any missing source text (FR-007, FR-008)
- [X] T027 [US2] Add the `generate` target to `Makefile`, run it, and commit the 94 PDFs in `seed/pdf/` (FR-009)

**Checkpoint**: Every seed package exists as PDFs that match the recorded outputs.

---

## Phase 5: User Story 3 - Automatic quality gates on every change (Priority: P2)

**Goal**: CI and pre-commit enforce 05 sections 7 and 8.

**Independent Test**: Quickstart section 3, steps 1 to 4.

### Tests for User Story 3

- [X] T028 [P] [US3] Unit tests for `tools/check_synthetic.py` (accepts `00-` tax IDs and `.example` emails, rejects others) in `backend/tests/unit/test_check_synthetic.py` (FR-017)

### Implementation for User Story 3

- [X] T029 [P] [US3] Create `.pre-commit-config.yaml` (ruff, mypy, prettier, eslint, gitleaks, end-of-file-fixer, trailing-whitespace, check-added-large-files excluding `seed/pdf/`, local hook blocking `.env`) and `.gitleaks.toml` (FR-012)
- [X] T030 [P] [US3] Implement `tools/check_synthetic.py` over `seed/` (FR-017)
- [X] T031 [US3] Create `.github/workflows/ci.yml` with jobs `backend-quality`, `backend-tests` (Postgres 16 service), `migrations` (up, down, up), `frontend-quality`, `frontend-tests` (Vitest and build), `security` (gitleaks, pip-audit, pnpm audit), `seed-sync` and `synthetic-data` (FR-010)
- [X] T032 [P] [US3] Create `.github/workflows/e2e.yml` (Compose up, then a Playwright smoke test of the shell page in `frontend/e2e/shell.spec.ts`) and `.github/workflows/codeql.yml`
- [X] T033 [P] [US3] Create `.github/dependabot.yml` (uv for Python so `uv.lock` updates too, npm, github-actions, docker, docker-compose, weekly), `.github/CODEOWNERS`, `.github/pull_request_template.md` (05 section 4 checklist) and `.github/ISSUE_TEMPLATE/bug.yml` and `task.yml`
- [X] T034 [US3] Add the `test`, `e2e`, `lint`, `fmt`, `docs`, `sync-seed` and `check-seed` targets to `Makefile` (FR-003)
- [X] T035 [US3] Run every `ci.yml` job's commands locally and record the results; confirm pre-commit blocks a `.env` file and a planted secret (SC-004)

**Checkpoint**: Every gate runs locally and is ready to run on GitHub once the repository is connected.

---

## Phase 6: User Story 4 - Repository ready for handover (Priority: P3)

**Goal**: The client team can run and understand the repository without help.

**Independent Test**: Quickstart section 4.

- [ ] T036 [P] [US4] Write `README.md`: what ARIAL is, synthetic-data warning, five-minute quickstart (including the WSL2 route for Windows), addresses, demo users, links to docs
- [ ] T037 [P] [US4] Write `CONTRIBUTING.md`: branching, Conventional Commits, PR rules and checklist, the branch protection settings to apply on GitHub, and local setup
- [ ] T038 [P] [US4] Write ADR-001 to ADR-009 from 05 section 9 in `docs/adr/` (MADR format), plus `docs/adr/0010-permissive-pdf-libraries.md` recording the PyMuPDF licence decision
- [ ] T039 [P] [US4] Write `docs/demo-runbook.md` (pre-demo checklist, start, reset, recovery if Docker or the model fails, Windows WSL2 steps) and `docs/architecture.md` (living version of 03, updated for F0)
- [ ] T040 [US4] Clone the repository into a temporary folder and follow only the README quickstart to the running shell page; fix any gap found (SC-005)

---

## Phase 7: Polish & Cross-Cutting Concerns

- [ ] T041 Confirm every F0 functional requirement (FR-001 to FR-017) is covered by a test or a recorded check, and list the mapping in `specs/001-repo-foundation/quickstart.md`
- [ ] T042 Update `CHANGELOG.md` with the F0 entry

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies.
- **Foundational (Phase 2)**: depends on Setup; blocks all stories.
- **US1 (Phase 3)** and **US2 (Phase 4)**: depend on Foundational; independent of each other.
- **US3 (Phase 5)**: depends on Foundational. T031 and T035 work best after US1 and US2 exist, so
  there are real tests and PDFs to check.
- **US4 (Phase 6)**: depends on US1 (the README describes `make demo`).
- **Polish (Phase 7)**: after all stories.

### Within Each Story

- Tests are written first and fail before the code that satisfies them.
- Models before services, services before routes, routes before the page.

### Parallel Opportunities

- Setup: T002, T003, T004 and T005 together.
- Foundational: T007, T011 and T014 alongside T006 and T008.
- US1: T015, T016, T017 and T020 together.
- US2: T023 and T024 together, while T025 is written.
- US3: T028, T029, T030, T032 and T033 together.
- US4: T036, T037, T038 and T039 together.

## Parallel Example: User Story 1

```text
Task: "Unit tests for the mail-host guard in backend/tests/unit/test_config.py"
Task: "Integration tests for /health and /system/as-of in backend/tests/integration/test_health.py"
Task: "Integration test for seed idempotency in backend/tests/integration/test_seed.py"
Task: "Shell page and Vitest test in frontend/src/app/"
```

## Implementation Strategy

### MVP First (User Story 1)

1. Phases 1 and 2.
2. Phase 3 (US1). Stop and validate with quickstart section 1: the environment starts with one
   command.

### Incremental Delivery

1. US1: the demo environment starts.
2. US2: the PDFs exist and match the recordings, which unblocks F1.
3. US3: the gates run, which protects F1 to F4.
4. US4: handover documents.

### Notes

- Commit after each task or logical group, using Conventional Commits.
- Mark each task `[X]` in this file when done.
- Total: 42 tasks (Setup 5, Foundational 9, US1 8, US2 5, US3 8, US4 5, Polish 2).
