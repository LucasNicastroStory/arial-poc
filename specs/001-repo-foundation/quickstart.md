# Quickstart validation: F0 Repository Foundation

Run these on a clean checkout to prove F0 works. Commands and targets are defined in
[contracts/make-targets.md](./contracts/make-targets.md).

## Prerequisites

- Docker Desktop (or Docker Engine) running, and `make`. On Windows, use a WSL2 terminal.
- For the developer checks only: uv and pnpm.

## 1. One-command start (User Story 1, SC-001)

1. `make demo`. Expect: four services healthy, then `Web: http://localhost:8080` and
   `Mail: http://localhost:8025` printed. Time it: under 10 minutes cold.
2. Open the web address. Expect: the ARIAL shell shows Web app, Service, Database and Mail catcher
   as up, "As of 15 Dec 2026" and the five seed users.
3. `curl -s localhost:8000/api/v1/health`. Expect the shape in
   [contracts/api-f0.openapi.yaml](./contracts/api-f0.openapi.yaml) with both components `up`.
4. Run `make demo` again. Expect: completes, and the `users` table still has exactly five rows.
5. `make reset`. Expect: data wiped and re-seeded; shell healthy again.
6. Stop Docker and run `make demo`. Expect: a plain message to start Docker first.

### Section 1 results (T022, 2026-12-10)

Run on the build sandbox (Linux, Docker Engine 29.10, base images already pulled).

| Step | Result | Time |
|---|---|---|
| 1. Cold start: build both images, start, migrate, seed | Pass; addresses printed | about 2 min (API image 75 s, web image 29 s, start 15 s) |
| 1. Warm start after `make stop` | Pass | 16 s |
| 2. Shell page | Pass: four components up, "As of 15 Dec 2026", five users | |
| 3. `/api/v1/health` | Pass: `{"status":"ok","components":{"database":"up","mail":"up"},...}` | |
| 4. Re-run while running | Pass; still five users | under 1 s |
| 5. Reset | Pass; re-seeded, five users | 17 s |
| 6. Docker not running | Pass: "Docker is not running. Start Docker Desktop..." and exit 2 | |
| Non-root (`make container-users`) | Pass: api 10001, db 70, mailpit 10002, web 101 | |

A first run on a Mac also downloads the four base images (roughly 400 MB), so allow 5 to 8
minutes on a typical connection. SC-001's 10-minute limit holds.

## 2. Document packages (User Story 2, SC-002)

1. `make generate`. Expect: 94 PDFs under `seed/pdf/`, and "source-text check: 94 files, 0 failures".
2. Open `seed/pdf/C/VerdeCanyon_Certificate_of_Insurance.pdf`. Expect: insured "Verde Canyon Food
   Company" and the synthetic footer.
3. Run `make generate` again and `git status`. Expect: no changes to `seed/pdf/`.

## 3. Quality gates (User Story 3, SC-003, SC-004)

1. `make lint` and `make test`. Expect both to pass, with no network calls to any model.
2. Open a pull request with a deliberate lint error. Expect the `backend-quality` check to fail and
   the merge to be blocked. (Needs the GitHub repository connected.)
3. Try to commit a file named `.env`. Expect pre-commit to block it.
4. Set `SMTP_HOST=smtp.gmail.com` and `ARIAL_ENV=demo`, then start the service. Expect it to refuse
   to start with a message about the mail host.

### Section 3 results (T035, 2026-12-10)

Every `ci.yml` job's commands, run locally on the build sandbox:

| Job | Result |
|---|---|
| `backend-quality` | Pass: ruff check and format, mypy strict (39 files), import-linter 2 contracts kept |
| `backend-tests` | Pass: 51 tests; coverage 85.5% against the 80% gate |
| `migrations` | Pass: upgrade head, downgrade base, upgrade head |
| `frontend-quality` | Pass: eslint, prettier, tsc |
| `frontend-tests` | Pass: 3 Vitest tests; production build |
| `security` | Pass: gitleaks (full history) no leaks; pip-audit and pnpm audit no known vulnerabilities |
| `seed-sync` | Pass |
| `synthetic-data` | Pass: 277 files, 0 problems |
| `e2e` (Playwright against the running stack) | Pass: 1 test |

Pre-commit: blocks a `.env` file ("`.env` files must never be committed...") and blocks a staged
file holding a planted Slack bot token (gitleaks rule `slack-bot-token`). Step 2 (a failing PR
blocks the merge) needs the branch protection settings in CONTRIBUTING.md applied on GitHub.

## 4. Handover readiness (User Story 4, SC-005)

1. Check that README, CONTRIBUTING, CHANGELOG, NOTICE, `.env.example`, `docs/demo-runbook.md` and
   `docs/adr/0001` to `0010` exist.
2. Have someone new follow the README quickstart without help.

### Section 4 results (T040, 2026-12-10)

Fresh clone of `001-repo-foundation` into an empty folder, following only the README: `make demo`
built both images and started all four services in 57 s (base images cached), printed both
addresses, and the Playwright smoke test passed against it. `make reset` and
`make container-users` passed. The build went through a TLS-inspecting proxy using a certificate
dropped into `docker/certs/`, which confirms the documented corporate-network route. One gap fixed:
`docker-compose.override.yml` (a local override file) is now git-ignored.

## 5. Requirement coverage (T041)

| Requirement | Covered by |
|---|---|
| FR-001 Folder layout | Fresh-clone check (section 4); `docs/architecture.md` lists differences from 05 section 2 |
| FR-002 One-command start | Section 1 results; fresh-clone check; `e2e.yml` (Compose up, then Playwright) |
| FR-003 Reset, test, e2e, lint, format, docs commands | `Makefile`; section 1 (reset) and section 3 (test, lint, e2e) results; `make docs` wrote `docs/openapi.json` |
| FR-004 Health status and shell page | `tests/integration/test_health.py`; `frontend/src/app/App.test.tsx`; `frontend/e2e/shell.spec.ts` |
| FR-005 As-of date from configuration | `tests/unit/test_config.py`; `test_health.py::test_as_of_matches_contract` |
| FR-006 Seed users, seed copy | `tests/integration/test_seed.py`; `test_health.py::test_users_lists_the_five_seed_users`; `seed-sync` CI job |
| FR-007 One PDF per document, footer on every page | `tests/integration/test_generator.py` (94 files, footer per page) |
| FR-008 Source text on recorded page, self-check | Generator self-check; `test_generator.py::test_self_check_fails_when_a_source_text_is_missing` |
| FR-009 PDFs committed | `test_generator.py::test_committed_pdfs_cover_every_recording` and `..._have_the_generated_text` |
| FR-010 CI on every pull request | `.github/workflows/ci.yml`; all jobs green on PR #1 |
| FR-011 No live model in tests | `tests/conftest.py::model_host_guard` (autouse) |
| FR-012 Pre-commit with secret scanning | Section 3 results (blocks `.env` and a planted token) |
| FR-013 Local mail only in demo and dev | `test_config.py` (settings and mailer guards) |
| FR-014 Configuration from the environment, fail fast | `test_config.py::test_invalid_values_fail_fast`; `.env.example` |
| FR-015 Handover documents | Section 4 file check; fresh-clone check |
| FR-016 Non-root containers, pinned images | `make container-users` (sections 1 and 4); digests in both Dockerfiles and `docker-compose.yml` |
| FR-017 Synthetic tax IDs and emails | `tests/unit/test_check_synthetic.py`; `synthetic-data` CI job |
