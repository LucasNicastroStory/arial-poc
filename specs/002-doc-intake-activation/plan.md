# Implementation Plan: F1 Document Intake and Loan Activation

**Branch**: `002-doc-intake-activation` | **Date**: 2026-12-10 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/002-doc-intake-activation/spec.md`

## Summary

F1 turns a loan package into an active loan. An ops analyst starts a package from the intake queue
(or uploads PDFs). Two agents, AG-01 (classify) and AG-02 (extract), read each document; in the
demo and in tests their outputs are replayed from the recordings in `seed/llm-recordings/`. Pure
domain functions then check completeness (BR-101), confidence (BR-102), consistency (BR-103) and
support (BR-104), using the BR-201 schedule for checks (c) and (d). The analyst resolves each flag
beside a rendered page of the source PDF with the source text highlighted, then activates. Activation
creates the loan, its contacts and document links, and links the mock servicing ledger.

F1 also adds the platform foundations: the acting user (demo user switcher, `X-User-Id`), a
permission guard on every route, a shared as-of date that demo users can change, an insert-only
audit log with a per-loan timeline and JSON export, idempotent writes, and RFC 9457 error
responses. Seeding loads the ten portfolio loans through the same pipeline as actor `seed`.

A prototype of the BR-101 to BR-104 checks and the BR-201 schedule, run against all sixteen
recorded packages, produced exactly the expected flags (C: 2, M: 1, N: 2 unsupported, O: 1, others:
0) and matched all sixteen expected schedule files to the cent.

## Technical Context

**Language/Version**: Python 3.12 (backend), TypeScript 6 strict (frontend). Unchanged from F0.

**Primary Dependencies**: Existing: FastAPI, Pydantic v2, SQLAlchemy 2, Alembic, psycopg 3,
pdfplumber, pypdfium2, Jinja2, WeasyPrint, httpx; React 19, TanStack Query, React Router 7.
New: `python-multipart` (uploads), `google-genai` (live model mode only), `openapi-typescript`
(dev, typed client), `@axe-core/playwright` (dev, accessibility). See research R2 and R9.

**Storage**: PostgreSQL 16 (new tables, migration `0002_intake`); a document store on a Docker
volume (`documents`) for uploaded PDFs and rendered page images.

**Testing**: pytest (unit, integration with the Postgres service, contract), Hypothesis (schedule
properties), Vitest, Playwright with axe. Golden tests against
`docs/spec-inputs/fixtures/expected_schedule_loan_*.csv`. No live model in any test.

**Target Platform**: Docker Compose on macOS, Linux and Windows (WSL2), as in F0.

**Project Type**: Web application (backend + frontend), monorepo.

**Performance Goals**: An 8-document package classifies and extracts within 3 minutes in live mode
(NFR-01); in recorded mode within 5 seconds. Data Review opens within 2 seconds.

**Constraints**: Deterministic domain core (no I/O, no clock, Decimal money). Synthetic data only.
Uploads up to 25 MB per file, 20 files per intake. Recorded mode needs no network.

**Scale/Scope**: 16 packages, 94 documents, 5 users; designed for up to 500 loans (NFR-02).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | F1 relevance | How the plan complies | Status |
|---|---|---|---|
| I. People decide, agents prepare | High | Agents only classify and extract. Every flag is resolved by a person (or by actor `seed` for seed data, audited as such). Activation is a person's action, and an intake can instead be declined with a required reason. Every flag resolution offers confirm, correct, or accept with a required reason | Pass |
| II. Deterministic numbers | High | BR-201 schedule and every BR-103 comparison run in `domain/` with `Decimal`, round-half-up in one helper. Agents never compute figures. Money is a decimal string in JSON | Pass |
| III. Time is an input | Medium | As-of date reaches the domain only through the `Clock` port; demo changes are stored and read through the port | Pass |
| IV. Everything is traceable | High | Every field keeps document, page and source text; the source text is verified on its page. Every agent run, user action and correction is audited in the same transaction, with model name, model version and prompt version. Audit table is insert-only with a database trigger | Pass |
| V. Uncertainty is surfaced | High | BR-102 thresholds, BR-103 checks and BR-104 unsupported flags route to a person. Activation is blocked while any flag is open; unsupported flags cannot be accepted | Pass |
| VI. Generated text is checked | Low | F1 generates no borrower-facing text | N/A |
| VII. Synthetic data, safe outputs | Medium | Only the synthetic seed PDFs exist to process; recorded mode sends nothing anywhere, and live mode sends only those PDFs to the model. The F0 mail and environment guards stay in force | Pass |
| VIII. Integration through ports | High | New ports: `LLM`, `DocumentStore`, `IntakeQueue`, `ServicingLedger`, `PageRenderer`. All writes accept `Idempotency-Key` | Pass |
| IX. Least privilege | High | Permission guard on every route from one table; tested for every role. Agents get only the document they read; no agent has a tool that writes | Pass |
| Workflow gates | High | Every `[POC]` requirement has a test; domain coverage 95%; demo steps 2 to 5, 18 and 19 automated in Playwright | Pass |

Re-check after Phase 1 design: **Pass**. The deviations from 03 below are recorded and do not
weaken any principle.

## Project Structure

### Documentation (this feature)

```text
specs/002-doc-intake-activation/
├── plan.md              # This file
├── research.md          # Phase 0 decisions R1 to R12
├── data-model.md        # Tables, statuses, flags, contacts
├── quickstart.md        # End-to-end validation guide
├── contracts/
│   ├── api-f1.openapi.yaml      # Endpoints added in F1
│   ├── recorded-llm.md          # How recorded outputs are found and replayed
│   └── permissions.md           # Action-to-role table enforced by the API
├── checklists/requirements.md
└── tasks.md             # Created by /speckit-tasks
```

### Source Code (repository root)

```text
backend/src/arial/
├── domain/                      # Pure: no I/O, no clock, no framework (import-linter)
│   ├── money.py                 # Decimal parsing and round-half-up (one place)
│   ├── dates.py                 # add_months
│   ├── terms.py                 # NoteTerms from extracted values
│   ├── schedule.py              # BR-201
│   └── intake/
│       ├── doc_types.py         # Section 10.1 types and required set
│       ├── names.py             # BR-103(a) name normalization
│       ├── completeness.py      # BR-101
│       ├── checks.py            # BR-102, BR-103 (a) to (g), BR-104
│       └── flags.py             # Flag codes and the Flag value object
├── application/
│   ├── ports.py                 # + LLM, DocumentStore, IntakeQueue, ServicingLedger, PageRenderer
│   ├── permissions.py           # Action-to-role table (contracts/permissions.md)
│   ├── audit.py                 # AuditWriter used inside each service transaction
│   ├── intake_service.py        # Start, upload, submit, classify, extract, check, resolve, activate
│   ├── loan_service.py          # Loan summary, contacts from fields
│   └── system_service.py        # As-of date
├── agents/
│   ├── schemas.py               # Classification and Extraction output schemas
│   ├── classifier.py            # AG-01
│   ├── extractor.py             # AG-02 (field list per type from 02 section 10.2)
│   └── prompts/ag01-classify-v1.md, ag02-extract-v1.md
├── adapters/
│   ├── llm/recorded.py          # RecordedLLM (contracts/recorded-llm.md)
│   ├── llm/gemini.py            # Live mode through google-genai
│   ├── documents/local.py       # LocalDocumentStore (content-addressed)
│   ├── documents/pages.py       # Page rendering (pypdfium2) and text location (pdfplumber)
│   ├── queue/seed.py            # SeedIntakeQueue
│   ├── ledger/mock.py           # MockLedgerAdapter
│   ├── clock/settings.py        # Clock backed by the stored demo as-of date
│   └── db/                      # models.py (+ new tables), repositories
├── api/
│   ├── deps.py                  # + current_user, require(action), idempotency
│   ├── problems.py              # RFC 9457 handlers
│   └── routes/                  # intake_queue.py, intakes.py, documents.py, loans.py, audit.py, system.py, users.py
└── seed/__main__.py             # + seeded loans through the intake pipeline

backend/migrations/versions/0002_intake.py
backend/tests/
├── unit/domain/                 # schedule golden + properties, completeness, checks, names, terms
├── unit/agents/                 # schema validation, retry-once, recorded lookup
├── integration/                 # per endpoint, permission matrix, audit immutability, idempotency, seeding
└── contract/                    # ledger and recorded-output contracts

frontend/src/
├── app/                         # routes, Header (as-of control, user switcher), ActingUser context
├── features/intake/             # QueuePage, IntakePage, ReviewPage, PageViewer, FlagList, ResolveForm
├── features/loans/              # LoansPage (minimal list), LoanSummaryPage
├── features/audit/              # AuditTimeline, export
├── api/                         # schema.d.ts (generated), client.ts
└── lib/                         # money and date formatting (strings only)
frontend/e2e/                    # intake-c.spec.ts, intake-m-n.spec.ts, permissions.spec.ts, a11y.spec.ts
```

**Structure Decision**: Keep the F0 monorepo layout and the ports-and-adapters packages from 05
section 2. Domain code for intake lives under `domain/intake/` so F2 to F4 rules sit beside it
without mixing.

## Delivery order

1. Domain: money, dates, terms, BR-201 schedule with golden and property tests, then BR-101 to
   BR-104 with tests for every rule and the C, M, N, O cases.
2. Platform: migration `0002_intake`, audit writer and trigger, current user, permission guard,
   problem responses, idempotency, stored as-of date.
3. Adapters: document store, page renderer and text locator, intake queue, mock ledger,
   RecordedLLM, then the live Gemini adapter.
4. Application services and API: queue start, upload, submit (background), classify, extract,
   checks, late files, resolve, activate, loan summary, audit timeline and export.
5. Seeding: ten portfolio loans through the pipeline as `seed`.
6. Frontend: header (switcher, as-of), queue, intake, Data Review with page viewer, loan summary,
   audit; generated API types.
7. End to end: demo steps 2 to 5, 18, 19; permission refusals; axe checks.

## Complexity Tracking

Deviations from `docs/spec-inputs/03-architecture.md`, each recorded so reviewers can see them.

| Deviation | Why needed | Simpler or prescribed alternative rejected because |
|---|---|---|
| AG-01 and AG-02 call Gemini through the `google-genai` SDK, not ADK (ADR-011) | Each agent is one structured call on one PDF with no tools; the SDK supports PDF input and response schemas directly | ADK adds a runner and session layer and a much larger dependency tree for no behaviour these two agents use. AG-03 and AG-04 can still adopt ADK in F2 and F3 |
| Flags are a table (`flags`), not a JSON list on each field, and are resolved with `POST /intakes/{id}/flags/{flag_id}/resolve` instead of `PATCH /intakes/{id}/fields/{field_id}` | A BR-103 failure involves several fields but is one decision; resolution, reason and audit belong to the flag | A JSON list per field would duplicate one decision across fields and make "all flags resolved" harder to enforce in the database |
| Pages are rendered to images on the server with pypdfium2, and highlights located with pdfplumber | Same libraries as ADR-010; the browser shows an image with highlight boxes, which is simple and testable in Python | A browser PDF engine (pdf.js) adds a large frontend dependency and puts text location in untested browser code |
| A minimal loan list and loan summary ship in F1 | The queue links an activated package to its loan, and the auditor needs a loan to open | The full portfolio and Loan 360 are F2; F2 replaces these pages |
| RecordedLLM finds recordings through the hashes of the committed PDFs, not the hash stored in each recording | F0 regenerated the PDFs with identical text but different bytes (F0 clarification) | Editing the recorded hashes would make `seed/` drift from the spec pack fixtures, which CI forbids |
