# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Changed

- Runtime images: Python 3.13 (with `requires-python`, CI and lint targets moved together),
  Node 26 LTS for the web build (Node 25 reached end of life in June 2026), nginx 1.31, and
  Mailpit 1.34, which fixes a crash that a crafted message could cause in its SMTP server.
- Dependabot labels image updates `e2e` so the images are built and the browser suite runs, moves
  Python minor versions and Node majors by hand only, and waits for Node majors to reach LTS.

## [0.5.0] - 2026-12-10

F4 Default management (`specs/005-default-management/`).

### Added

- Default tab on Loan 360 for loans in default review or later: eligibility (BR-401), the
  evidence (past-due installments, late charges, total, cure period, default rate, notice
  parties) and a draft notice preview. Collections initiate with an internal reason.
- Maker-checker (BR-402): only a credit officer who did not initiate the case can approve or
  reject it; the initiator can withdraw their own pending case. Only a pending case can change
  (BR-403), and repeating a transition changes nothing.
- On approval the loan is in default, the notice of default (BR-404) is generated as a PDF dated
  and signed on the approval date, stored with the loan's documents, the delinquency and
  broken-promise alerts are superseded and AL-10 opens (BR-405). Marking the notice sent, with the
  method and date, actions AL-10.
- My Work for the credit officer: default cases awaiting a decision, oldest first.
- The audit timeline names every F3 and F4 action.

### Fixed

- Amount detection in the fact check scans linearly, so edited outreach text cannot cause slow
  matching (CodeQL `py/polynomial-redos`).

## [0.4.0] - 2026-12-10

F3 Journey stages, alerts and outreach (`specs/004-alerts-outreach/`).

### Added

- Alert rules AL-01 to AL-10 evaluated as of the as-of date, matching the fixture for all sixteen
  loans; one alert per rule, loan and anchor, with superseding, resolving and reopening by key
  (BR-302, BR-303). Evaluated on activation, on any as-of change, at start-up and on request.
- My Work for the RM and collections: open alerts sorted by severity then due date, each with why
  it fired, the recommended action and the due date. Snooze and dismiss for the owner role, with
  the critical-alert limits (BR-304).
- Reach out by email from an alert: AG-04 drafts from the loan's facts, every amount and date is
  checked and marked if unmatched, Send stays blocked until each is fixed or confirmed (audited),
  and the email goes only to the local mail catcher and a `.example` contact on the loan.
- Call logging with outcomes and promises to pay; a broken promise opens AL-09.
- Timeline tab with the stage history and key events; the communications log; last contact on
  Loan 360; real open-alert counts on the portfolio.
- Seeded communications for Loans B, G, H, I and K.

## [0.3.0] - 2026-12-10

F2 Loan 360 workspace (`specs/003-loan-360/`).

### Added

- Domain engine: payment application, installment status, delinquency and buckets, late
  charges, payoff estimate, days to maturity, default rate (BR-202 to BR-208) and the journey
  stage with its history (BR-301), proved against every value in
  `expected_values_2026-12-15.json` for all sixteen loans.
- Portfolio with stage, DPD, open alerts, next due date and RM; filters and sorting; a banner
  for packages waiting in the intake queue.
- Loan 360: header, key figures with the as-of date, every extracted term with a link to its
  source page, payoff breakdown, and a loan brief whose amounts and dates are checked against
  its facts.
- Schedule tab with status, paid date and days late, balloon label, totals, a principal and
  interest chart with the balance below, and CSV export.
- Payments tab with ledger history, late-payment summary and the past-due split; a "No payment
  data" warning when the ledger has no record.
- Contacts: add and edit (ops, RM, collections) with the extracted values kept and every change
  audited; demo emails must end in `.example`.
- Seeded default cases for Loans H (pending) and I (approved) so their stages are right.

### Changed

- Activation returns the Loan 360 view. The loans list and summary pages are replaced by the
  portfolio and Loan 360.

## [0.2.0] - 2026-12-10

F1 Document intake and loan activation (`specs/002-doc-intake-activation/`).

### Added

- Intake queue with the six demo packages (C, L, M, N, O, P), and an upload path for new PDFs
  (PDF only, 25 MB limit, duplicates refused).
- AG-01 classifies each PDF and AG-02 extracts its fields with the source text and page. Recorded
  mode replays stored outputs; live mode calls Gemini through `google-genai` (ADR-011).
- Completeness (BR-101), confidence thresholds (BR-102), cross-document checks (BR-103) and
  unsupported terms (BR-104), with flags that are confirmed, corrected or accepted with a reason.
- Data Review screen with the PDF page and the source text highlighted.
- Activation creates the loan, its amortization schedule (BR-201), contacts and the ledger link;
  decline ends an intake with a reason and returns the package to the queue.
- Ten seed loans (A, B, D to K) loaded through the same pipeline at start-up.
- Loans list and loan summary (terms, schedule, contacts, documents, audit).
- Insert-only audit trail with agent, model and prompt versions; audit timeline and JSON export for
  the credit officer and auditor.
- Header user switcher, one permission table for every route and role, idempotent POSTs,
  RFC 9457 errors, and an editable as-of date in demo mode.
- Playwright tests for the Loan C, M and N flows, role refusals and axe WCAG 2.1 AA checks.
- CI fails if `docs/openapi.json` or the frontend API types are stale; 95% coverage gate for the
  domain core.

### Changed

- The app opens on the intake queue; the health view moved to the System page.
- Secondary text colour darkened to meet WCAG AA contrast.

## [0.1.0] - 2026-12-10

F0 Repository foundation (`specs/001-repo-foundation/`).

### Added

- `make demo` starts PostgreSQL, the API, the web app and the Mailpit mail catcher, applies
  migrations and loads the five seed users. `make stop`, `make reset` and `make seed` manage it.
- Shell page showing each component's health, the as-of date (15 Dec 2026) and the seed users.
- API: `GET /api/v1/health`, `GET /api/v1/system/as-of`, `GET /api/v1/users`.
- Settings from environment variables that stop start-up on invalid values and refuse a non-local
  mail host in demo and dev.
- Synthetic PDF generator and the 94 generated loan documents for loans A to P, each checked so
  every recorded source text is on its recorded page.
- CI (`ci.yml`, `e2e.yml`, `codeql.yml`), Dependabot, pre-commit with gitleaks, and checks that
  seed data matches the fixtures and stays synthetic.
- README, CONTRIBUTING, demo runbook, architecture document and ADR-001 to ADR-010.
