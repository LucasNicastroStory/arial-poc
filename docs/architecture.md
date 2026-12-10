# ARIAL architecture (living document)

This is the current state of the system, kept in step with the code. The full target design is
in [spec-inputs/03-architecture.md](spec-inputs/03-architecture.md); decisions are recorded in
[adr/](adr/). Last updated for **F4 Default management** (2026-12-10).

## Shape

Ports and adapters around a deterministic domain core (ADR-002):

- **Domain core** (`backend/src/arial/domain/`): pure functions for every figure. No framework,
  database, network or clock access. F1 adds money and date rules, the amortization schedule
  (BR-201), and the intake checks: completeness (BR-101), confidence thresholds (BR-102),
  cross-document consistency (BR-103) and unsupported terms (BR-104). F2 adds `servicing.py`
  (payment application, status, delinquency, late charges, payoff: BR-202 to BR-208),
  `stage.py` (journey stage and history, BR-301), `brief.py` and `factcheck.py` (the brief's
  facts payload and the amount and date check). F3 adds `alerts.py` (AL-01 to AL-10 as of D)
  and `outreach.py` (recorded-mode email templates from facts). F4 adds `default.py`
  (eligibility, evidence and the notice of default: BR-401, BR-404). Coverage gate 95%.
- **Application layer** (`application/`): use cases and the ports they depend on. Ports: `Clock`,
  `Mailer`, `LLM`, `Writer`, `DocumentStore`, `PageRenderer`, `IntakeQueue`, `ServicingLedger`.
  F4 adds the `NoticeRenderer` port. Services: `IntakeService`, `LoanService` (snapshot on read, portfolio, panels, contacts),
  `BriefService`, `AlertService` (evaluate and reconcile, work queue, snooze, dismiss),
  `OutreachService` (drafts, fact check, send, calls), `DefaultService` (preview, initiate,
  withdraw, decide, notice, notice sent), the timeline, `SystemService`; one permission table
  (`permissions.py`) and the audit writer
  (`audit.py`).
- **Agents** (`agents/`): AG-01 classifies a PDF's document type, AG-02 extracts fields with the
  source text and page for each, AG-03 writes the loan brief from a facts payload. They only read,
  label and summarise; every decision is domain code. Prompts are versioned files in
  `agents/prompts/`. In recorded mode AG-03 is a deterministic template writer (model `template`).
- **Adapters** (`adapters/`): Postgres, the settings-backed clock, local document storage, PDF page
  rendering and text location, the notice of default renderer (Jinja2 and WeasyPrint), a fixed
  clock for past business dates, the seed intake queue, the mock servicing ledger, the recorded and
  live (Gemini) model clients, SMTP to Mailpit, health probes.
- **API** (`api/`): FastAPI under `/api/v1`. `bootstrap.py` is the composition root, the only
  place adapters are wired to ports.

import-linter enforces two contracts in CI: the domain imports nothing outside itself, and layers
depend downwards only (`api` → `application` → `domain`).

## Running system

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

## Intake flow (F1)

```mermaid
flowchart LR
    Q["Queue package<br/>or upload"] --> U["UPLOADED"]
    U -->|"AG-01 per PDF"| C["CLASSIFYING"]
    C -->|"type below 0.80"| CR["CLASSIFICATION_REVIEW"]
    CR -->|"user confirms type"| C
    C -->|"required type missing"| I["INCOMPLETE"]
    C -->|"types complete"| E["EXTRACTING"]
    E -->|"named guarantor has no guaranty"| I
    I -->|"late file added"| C
    E -->|"AG-02, then BR-102 to BR-104"| R["DATA_REVIEW"]
    R -->|"every flag resolved"| A["ACTIVE<br/>loan, schedule, contacts, ledger link"]
    R -->|"reason required"| D["DECLINED"]
```

BR-101 is checked twice: required document types after classification, then one guaranty per
guarantor named in the loan agreement after extraction (this is how Loan C's missing guaranty is
caught). Agents run in a background task after Submit; the web app polls the intake. Each run writes an
audit event naming the agent, model, model version and prompt version. In recorded mode (the demo
default) the model client returns the output stored in `seed/llm-recordings/` for that prompt
version and file hash, so every run is identical and needs no network.

Flags carry a code (for example `LOW_CONFIDENCE`, `INSURED_NAME_MISMATCH`, `UNSUPPORTED`) and must be
confirmed, corrected, or accepted with a reason of at least three characters. `UNSUPPORTED` terms
can only be corrected, so a fixed-rate, 30/360, monthly loan is the only kind that activates.
Activation locks the intake row, creates the loan and its schedule from the domain functions,
copies contacts, and links the loan in the mock ledger.

Seed loans A, B, D to K go through the same pipeline at start-up, as the `seed` system actor, so
their audit trail matches a real intake. Packages C and L to P wait in the queue.

## Loan figures (F2)

Every figure on the portfolio and Loan 360 is computed on read: the loan's extracted note terms
give the schedule (BR-201); the servicing ledger's transactions dated on or before the as-of date
are applied to it (BR-202); status, delinquency, late charges and payoff follow (BR-203 to
BR-206); default cases and DPD give the journey stage (BR-301). Nothing computed is stored, so
changing the as-of date changes every figure at once. The ten seeded loans take about 10 ms each.

The loan brief is written from a facts payload (every value preformatted, each with its source:
a document page or a named figure). Any point containing an amount or date that is not in the
payload is dropped and the drop is audited. Briefs are cached by the SHA-256 of the payload, so
they are rewritten only when the as-of date or the loan's data changes.

## Alerts and outreach (F3)

`domain/alerts.evaluate` returns the alerts that fire as of D. `AlertService` reconciles them with
the stored rows: new keys open, live alerts get the latest figures, a higher delinquency alert
supersedes a lower one, alerts that stop firing resolve, and alerts the system closed reopen if
they fire again (people's decisions never reopen). Evaluation runs on activation, after every
as-of change (all loans), at start-up and on request.

An outreach draft is written by AG-04 from a facts payload. Every amount and date in the subject
and body is found with its position and compared with the payload; unmatched values come back
with offsets so the web app can mark them, and Send is refused until each is fixed or confirmed.
Sending goes through the `Mailer` port (SMTP to Mailpit), logs a communication and actions the
alert.

## Default management (F4)

`domain/default.py` decides eligibility (default review and no pending or approved case),
assembles the evidence from the servicing snapshot and the loan's notice contacts, and builds the
notice. `DefaultService` stores the evidence with the case at initiation, enforces maker-checker
in the service as well as through the permission table, and on approval computes the figures as
of the approval date, renders the PDF (the synthetic-template footer on every page), stores it as
a `NOTICE_OF_DEFAULT` document with no intake, and re-evaluates alerts with the delinquency rules
superseded. Once a case is approved, AL-03 to AL-06 and AL-09 no longer fire; AL-10 fires until
the notice is marked sent.

## API

| Endpoint | Returns |
|---|---|
| `GET /api/v1/health` | `status` (`ok` or `degraded`), database and mail `up`/`down`, version, as-of date. Always 200 while the API runs. |
| `GET`, `PUT /api/v1/system/as-of` | The as-of date; changing it is demo-only |
| `GET /api/v1/users`, `GET /api/v1/me` | Seed users; the acting user and their allowed actions |
| `GET /api/v1/intake-queue`, `POST …/{key}/start` | The six waiting packages; start one as an intake |
| `POST /api/v1/intakes`, `POST …/documents`, `…/submit`, `…/late-files`, `…/retry` | Upload path and processing |
| `PATCH …/documents/{id}`, `GET …/fields`, `POST …/flags/{id}/resolve` | Classification review and Data Review |
| `POST …/activate`, `POST …/decline` | End an intake |
| `GET /api/v1/documents/{id}/file`, `…/pages/{n}` | The PDF and a rendered page image |
| `GET /api/v1/loans` | Portfolio rows with stage, DPD, alerts, next due and RM; filters and sort |
| `GET /api/v1/loans/{id}` | Loan 360: header, key figures, sourced term panels, documents |
| `GET …/schedule`, `…/schedule.csv`, `…/payments`, `…/payoff`, `…/brief` | Loan 360 tabs |
| `GET`, `POST …/contacts`, `PATCH …/contacts/{id}` | Contacts; edits keep the extracted values |
| `GET /api/v1/alerts`, `GET …/loans/{id}/alerts`, `POST /alerts/evaluate`, `…/snooze`, `…/dismiss` | Work queue and alerts |
| `POST …/loans/{id}/outreach/drafts`, `GET`, `PATCH /outreach/{id}`, `POST …/send` | Outreach |
| `POST …/loans/{id}/calls`, `GET …/communications`, `GET …/timeline` | Calls, communications, timeline |
| `GET …/loans/{id}/default-cases/preview`, `POST …/loans/{id}/default-cases` | Eligibility, evidence and draft notice; initiate |
| `GET /api/v1/default-cases`, `GET …/{id}`, `POST …/withdraw`, `…/decision`, `…/notice-sent` | Default cases and their transitions |
| `GET /api/v1/loans/{id}/audit`, `…/audit/export` | Audit timeline (credit officer and auditor) |

Every request names the acting user in `X-User-Id` (demo mode has no passwords): 401 if missing or
unknown, 403 if the role lacks the action. POSTs accept an `Idempotency-Key`. Errors are RFC 9457
problem details. `make docs` exports `docs/openapi.json` and regenerates the frontend types; CI
fails if either is stale. Contracts:
[specs/002-doc-intake-activation/contracts/](../specs/002-doc-intake-activation/contracts/).

## Data

| Table | Holds |
|---|---|
| `users` | Five seed users; role and `.example` email checked by constraints |
| `intakes` | One per package; status, source, at most one live intake per queue package |
| `documents` | Each PDF: hash, type, classification confidence, stored path. Notices of default have no intake |
| `extracted_fields` | Each field: value, confidence, source text, page, highlight boxes |
| `flags` | Open and resolved flags with the resolution, reason and who resolved it |
| `loans`, `contacts` | Active loans (principal and rate as exact decimals) and their contacts, with the extracted values kept when a contact is edited |
| `default_cases` | Default cases: status, reasons, initiator and approver, the evidence at initiation, the notice document, notice sent date and method |
| `loan_briefs` | AG-03 briefs, one per loan and facts payload |
| `alerts` | One row per rule, loan and anchor, with status history in the audit log |
| `communications`, `outreach` | Emails sent and calls logged; AG-04 drafts with their facts and confirmations |
| `audit_events` | Insert-only; a database trigger rejects updates and deletes |
| `idempotency_keys` | Replayed responses for repeated POSTs |
| `system_settings` | The as-of date when changed from the default |

Migrations: `0001_users`, `0002_intake`, `0003_loan360`, `0004_alerts`, `0005_default`. PDFs are stored in the `documents` volume.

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
| Agent framework | ADK | `google-genai`, one call per agent run | Each agent is a single structured call (ADR-011) |
| Journey stage | F3 (04 build order) | Computed in F2; history display and alerts in F3 | Demo steps 1 and 7 are F2 checkpoints |
| Stage history | "Keep stage history" | Derived on read from the same inputs | Always reproducible; cannot drift |
| AG-04 in recorded mode | Replays stored outputs | Template per alert rule from the facts | No recordings exist for outreach drafts |
| AG-03 in recorded mode | Replays stored outputs | Deterministic template writer from the facts | No recordings exist for briefs, and the facts change with the as-of date |
| Notice figures | Not specified | As of the approval date; the case shows the evidence at initiation too | BR-404 dates the notice on approval |
| Schedule chart | Not specified | Two charts on one x-axis: payment split, then balance | One y-axis per chart; a balloon far above the regular payment is drawn as a broken bar |
