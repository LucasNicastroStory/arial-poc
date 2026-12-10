# Contributing to ARIAL

## Tools

To run the demo you only need Docker. To change code you also need:

| Tool | Install on a Mac | Used for |
|---|---|---|
| uv | `brew install uv` | Python 3.13, backend dependencies, tests |
| Node 26 (LTS) and pnpm 9 | `brew install node@26`, then `npm install -g pnpm@9.15.4` | Frontend |
| pre-commit | `uv tool install pre-commit`, then `pre-commit install` in the repo | Checks before each commit |

The PDF generator test needs Pango (`brew install pango`). Without it that test is skipped locally,
and CI still runs it.

Then:

```bash
cd backend && uv sync && cd ..
cd frontend && pnpm install && cd ..
make test    # starts the database container if needed
make lint
```

## How work flows

Every feature goes through Spec Kit: specify, clarify, plan, tasks, analyze, implement. The output
of each step is committed under `specs/NNN-feature/`. Code must trace back to a requirement ID
(FR, BR or US) in the spec.

## Branches

- Trunk-based. Branch off `main`, keep branches short-lived.
- Feature branches use the numbered name Spec Kit creates, for example `002-intake`.
- Other branches: `chore/…`, `fix/…`, `docs/…`.

## Commits

[Conventional Commits](https://www.conventionalcommits.org/), for example:

```text
feat(loan360): add payoff estimate panel
fix(intake): keep low-confidence flag after re-extraction
docs(adr): record the ledger port decision
```

## Pull requests

- Under about 400 changed lines of code, not counting generated files and fixtures. Split larger
  work.
- Fill in the template: spec and task IDs, requirement IDs covered, tests added, screenshots for
  UI changes, and the checklist.
- At least one approving review. CODEOWNERS covers the domain core, prompts and templates.
- Squash merge only, then delete the branch.

## Branch protection (apply once on GitHub)

In **Settings → Branches → Add branch ruleset** (or classic branch protection) for `main`:

- Require a pull request before merging, with 1 approval.
- Dismiss stale approvals when new commits are pushed.
- Require review from Code Owners.
- Require status checks to pass, and require branches to be up to date. Select:
  `backend-quality`, `backend-tests`, `migrations`, `frontend-quality`, `frontend-tests`,
  `security`, `seed-sync`, `synthetic-data`, and `analyze (python)` and
  `analyze (javascript-typescript)` from CodeQL. The checks appear in the list after they have run
  once.
- Require linear history. Block force pushes. Do not allow deletions.
- In **Settings → General → Pull Requests**, allow squash merging only and turn on
  "Automatically delete head branches".

## Rules that CI enforces

- Money is `Decimal`, never `float`. Domain and application code never read the system clock; the
  date comes in through the `Clock` port.
- The domain core imports no framework, database or HTTP code (import-linter).
- Tests never call a live model. Recorded outputs in `seed/llm-recordings/` stand in.
- Seed data stays synthetic: tax IDs start `00-`, emails end `.example` (`make check-synthetic`).
- `seed/` matches `docs/spec-inputs/fixtures/` (`make check-seed`). Change the fixtures, then run
  `make sync-seed`.
- After changing a PDF template, run `make generate` and commit the updated files in `seed/pdf/`.
- Never commit `.env` or any secret. Pre-commit and CI both scan for secrets.
