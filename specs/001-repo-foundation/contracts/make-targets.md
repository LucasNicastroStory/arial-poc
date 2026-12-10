# Command-line contract: Makefile targets

Every target exits non-zero on failure and prints a plain message saying what to do next.

| Target | Does | Needs |
|---|---|---|
| `make demo` | Checks Docker is running; builds and starts `db`, `api`, `web`, `mailpit`; waits for health; migrates and seeds; prints `Web: http://localhost:8080` and `Mail: http://localhost:8025` | Docker |
| `make stop` | Stops the containers, keeping data | Docker |
| `make reset` | Removes containers, the database volume and the document volume, then runs `make demo` | Docker |
| `make seed` | Re-runs the idempotent seed loader in the running `api` container | Running demo |
| `make test` | Starts `db` if needed; runs backend pytest (unit, integration, contract) and frontend Vitest; no live model calls | Docker, uv, pnpm |
| `make e2e` | Runs Playwright against the running demo (from F1) | Running demo, pnpm |
| `make lint` | ruff, mypy, import-linter, eslint, prettier check, `tsc --noEmit` | uv, pnpm |
| `make fmt` | ruff format and prettier write | uv, pnpm |
| `make generate` | Regenerates the PDFs in `seed/pdf/` inside the `api` image and runs the source-text self-check | Docker |
| `make sync-seed` | Copies `docs/spec-inputs/fixtures` into `seed/`; `make check-seed` fails on drift | Python 3 |
| `make docs` | Exports the OpenAPI schema to `docs/openapi.json` | uv |

Ports: web 8080, API 8000, Mailpit UI 8025 and SMTP 1025, Postgres 127.0.0.1:55432 (for local
tests only). Each can be changed in `.env`.
