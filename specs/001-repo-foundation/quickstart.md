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

## 4. Handover readiness (User Story 4, SC-005)

1. Check that README, CONTRIBUTING, CHANGELOG, NOTICE, `.env.example`, `docs/demo-runbook.md` and
   `docs/adr/0001` to `0009` exist.
2. Have someone new follow the README quickstart without help.
