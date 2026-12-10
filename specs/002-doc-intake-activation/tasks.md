---

description: "Task list for F1 Document Intake and Loan Activation"
---

# Tasks: F1 Document Intake and Loan Activation

**Input**: Design documents from `specs/002-doc-intake-activation/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Required. The constitution requires a test for every `[POC]` requirement, domain logic
tested against the fixtures, and an automated demo script. Tests come before the code they test.

**Story labels**: `[US1]` to `[US7]` are the spec's user stories (spec.md), not the source IDs.
Mapping: US1 = US-21 queue; US2 = US-01 and US-02 upload and completeness; US3 = US-03 review;
US4 = US-04 activation; US5 = FR-903 to FR-905 roles, switcher and as-of; US6 = US-05 audit;
US7 = seeded portfolio. Each task names the source requirement IDs it covers.

**Order**: domain and golden tests first, then platform, then adapters (Phase 2); then services, API
and UI per story; then seeding; then end-to-end and polish.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to

## Path Conventions

Backend `backend/src/arial/`, backend tests `backend/tests/`, frontend `frontend/src/`, e2e
`frontend/e2e/`. Paths below are relative to the repository root.

---

## Phase 1: Setup

**Purpose**: Dependencies and configuration F1 needs.

- [ ] T001 Add `python-multipart` and `google-genai` to `backend/pyproject.toml` dependencies and `hypothesis` to the dev group; run `uv lock`; add `ARIAL_MODEL` and `ARIAL_DOCUMENT_DIR` (default `/data/documents`) to `backend/src/arial/config.py` and `.env.example` (research R2, R5)
- [ ] T002 [P] Add `openapi-typescript` and `@axe-core/playwright` to `frontend/package.json` dev dependencies with a `gen:api` script writing `frontend/src/api/schema.d.ts` from `docs/openapi.json` (research R9)
- [ ] T003 [P] Add a `documents` named volume mounted at `/data/documents` on the `api` service in `docker-compose.yml`, and raise `client_max_body_size` to `26m` in `frontend/nginx.conf` (FR-101, research R5)
- [ ] T004 [P] Write ADR-011 "Gemini through google-genai for single-call agents" in `docs/adr/0011-google-genai-for-single-call-agents.md` and list it in `docs/adr/README.md` (plan Complexity Tracking)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The pure domain core, the platform every route needs, and the adapters. No user story
can start until this phase is complete.

### Domain: tests first

- [ ] T005 [P] Unit tests for `parse_money`, `parse_pct`, `round_half_up` (2 decimals) and `add_months` in `backend/tests/unit/domain/test_money_dates.py` (Constitution II)
- [ ] T006 [P] Golden tests: for each of the sixteen packages, build `NoteTerms` from its recorded note fields and assert `build_schedule` equals `docs/spec-inputs/fixtures/expected_schedule_loan_<key>.csv` on every column to the cent, in `backend/tests/unit/domain/test_schedule_golden.py` (BR-201, FR-110, NFR-03, SC-003)
- [ ] T007 [P] Hypothesis property tests: principal paid sums to the original principal, balances never negative, final closing balance zero, percents sum to 100.00 within rounding, in `backend/tests/unit/domain/test_schedule_properties.py` (BR-201)
- [ ] T008 [P] Unit tests for BR-101: complete package; missing note, agreement or application; guarantor named with and without a matching guaranty; "None" guarantors; `OTHER` documents ignored; the exact Loan C message, in `backend/tests/unit/domain/test_completeness.py` (BR-101, FR-104)
- [ ] T009 [P] Unit tests for BR-102 thresholds (0.80 classification, 0.90 field, boundaries), BR-103 (a) to (g) one pass and one fail each, and BR-104 (variable rate, Actual/360, non-monthly), including the expected flag code and primary field per research R7, in `backend/tests/unit/domain/test_checks.py` (BR-102, BR-103, BR-104, FR-106)
- [ ] T010 [P] Fixture tests: run completeness and every check on the recorded fields of all sixteen packages and assert exactly the expected flags (C: LOW_CONFIDENCE on grace_days and INSURED_NAME_MISMATCH; M: INSTALLMENT_MISMATCH; N: two UNSUPPORTED; O: AMOUNT_MISMATCH on LOAN_AGREEMENT.loan_amount; all others none), in `backend/tests/unit/domain/test_checks_fixtures.py` (SC-002)
- [ ] T011 [P] Unit tests for borrower-name normalization (case, punctuation, suffixes Inc, LLC, Co, Corp, Company) in `backend/tests/unit/domain/test_names.py` (BR-103(a), BR-103(f))

### Domain: implementation

- [ ] T012 Implement `backend/src/arial/domain/money.py` and `backend/src/arial/domain/dates.py` (Decimal only, one round-half-up helper) (Constitution II)
- [ ] T013 Implement `NoteTerms` (frozen dataclass, built from extracted string values with typed parsing) in `backend/src/arial/domain/terms.py` (FR-105, data-model.md "Domain value objects")
- [ ] T014 Implement `build_schedule(terms) -> list[ScheduledInstallment]` exactly as BR-201 in `backend/src/arial/domain/schedule.py` (BR-201, FR-110)
- [ ] T015 [P] Implement document types and the required set in `backend/src/arial/domain/intake/doc_types.py`, and name normalization in `backend/src/arial/domain/intake/names.py` (02 section 10.1, BR-103(a))
- [ ] T016 Implement `completeness(documents, guarantors_named) -> CompletenessReport` in `backend/src/arial/domain/intake/completeness.py` (BR-101, FR-104)
- [ ] T017 Implement flag codes and the `Flag` value object in `backend/src/arial/domain/intake/flags.py`, and `run_checks(fields_by_doc, schedule) -> list[Flag]` with BR-102, BR-103 (a) to (g) and BR-104 in `backend/src/arial/domain/intake/checks.py`, using primary fields from research R7 (BR-102, BR-103, BR-104, FR-106)

### Platform

- [ ] T018 Create migration `backend/migrations/versions/0002_intake.py` and models in `backend/src/arial/adapters/db/models.py` for every table in data-model.md, with the constraints on `data-model.md` `intakes.status` (including `DECLINED`), `intakes.queue_key` (partial unique index), `intakes.declined_by`, `intakes.declined_at`, `intakes.decline_reason`, `documents.size_bytes`, `documents.sha256` (unique per intake), `documents.doc_type`, `documents.doc_type_confidence`, `documents.state`, `extracted_fields.value_type`, `extracted_fields.confidence`, `extracted_fields.page`, (`document_id`, `key`) unique, `flags.code`, `flags.status`, `flags.resolution` (no CONFIRMED or ACCEPTED for UNSUPPORTED), `flags.reason`, `loans.loan_number` (unique, FR-111), `loans.status`, `loans.principal`, `loans.annual_rate`, `loans.intake_id` (unique), `loans.stage_evaluation`, `contacts.role`, `audit_events.actor_type`, `audit_events.model_version`, `idempotency_keys.user_id` and `idempotency_keys.key` (primary key), `system_settings` (one row); money `NUMERIC(18,2)`, rates `NUMERIC(9,6)`
- [ ] T019 Integration test that `UPDATE` and `DELETE` on `audit_events` raise, and that the migration upgrades, downgrades and upgrades again, in `backend/tests/integration/test_audit_immutable.py` (FR-901, Constitution IV)
- [ ] T020 Add the audit trigger to `0002_intake.py`, and implement `AuditWriter` (insert and select only; writes in the caller's transaction) in `backend/src/arial/application/audit.py` (FR-901, data-model.md `audit_events.*`)
- [ ] T021 [P] Implement RFC 9457 problem responses (`type`, `title`, `status`, `detail`) and exception mapping in `backend/src/arial/api/problems.py` (03 section 9)
- [ ] T022 Write the permission table in `backend/src/arial/application/permissions.py` matching `specs/002-doc-intake-activation/contracts/permissions.md`, and `current_user` (401) and `require(action)` (403) dependencies in `backend/src/arial/api/deps.py` (FR-903, FR-905)
- [ ] T023 [P] Integration tests for idempotency: same key and body returns the stored response, same key with a different body returns 409, keys are per user, in `backend/tests/integration/test_idempotency.py` (research R10, Constitution VIII)
- [ ] T024 Implement the idempotency dependency in `backend/src/arial/api/idempotency.py`, keyed on `data-model.md` `idempotency_keys.user_id` and `idempotency_keys.key`, ignoring and pruning rows by `idempotency_keys.created_at` after 24 hours (research R10)
- [ ] T025 Implement `SettingsClock` (stored as-of date, else `ARIAL_AS_OF_DATE`) in `backend/src/arial/adapters/clock/settings.py` and wire it as the `Clock` in `backend/src/arial/api/deps.py` (FR-904, research R11, data-model.md `system_settings.as_of_date`)

### Adapters

- [ ] T026 Add the `LLM`, `DocumentStore`, `IntakeQueue`, `ServicingLedger` and `PageRenderer` protocols to `backend/src/arial/application/ports.py` (Constitution VIII, 03 section 10)
- [ ] T027 [P] Contract tests: `MockLedgerAdapter` returns transactions matching `specs/001-repo-foundation/contracts/ledger.schema.json` for every seed ledger and `None` for an unknown loan number, in `backend/tests/contract/test_ledger_adapter.py` (FR-110)
- [ ] T028 [P] Implement `MockLedgerAdapter` reading `seed/ledger/<loan_number>.json` in `backend/src/arial/adapters/ledger/mock.py` (FR-110)
- [ ] T029 [P] Implement `LocalDocumentStore` (content-addressed by SHA-256, page image cache) in `backend/src/arial/adapters/documents/local.py` (FR-102, research R5)
- [ ] T030 [P] Unit tests for page rendering and source-text location (boxes found for every recorded field on Loan C's note, including the small-print clause; not found for absent text) in `backend/tests/unit/adapters/test_pages.py` (FR-107, research R3, R6)
- [ ] T031 Implement `PdfPages` (render with pypdfium2; locate text with pdfplumber using the F0 generator's normalization) in `backend/src/arial/adapters/documents/pages.py` (FR-107, research R3, R6)
- [ ] T032 [P] Implement `SeedIntakeQueue` (packages with a `queue` entry, files from `seed/pdf/`, held-back files, newest first) in `backend/src/arial/adapters/queue/seed.py` (FR-113, FR-114, 02 section 10.4)
- [ ] T033 [P] Agent tests: output schemas validate every recording; a schema-invalid output is retried once then fails; `RecordedLLM` finds all 94 documents by prompt version and file hash, reports model and model version `recorded`, and raises `NoRecording` for an unknown file, in `backend/tests/unit/agents/test_agents.py` (FR-103, FR-105, Constitution IV, contracts/recorded-llm.md)
- [ ] T034 Implement output schemas and the retry-once rule in `backend/src/arial/agents/schemas.py`, AG-01 in `backend/src/arial/agents/classifier.py`, AG-02 with the 02 section 10.2 field lists in `backend/src/arial/agents/extractor.py`, and prompts `ag01-classify-v1.md` and `ag02-extract-v1.md` in `backend/src/arial/agents/prompts/` (FR-103, FR-105)
- [ ] T035 Implement `RecordedLLM` per `contracts/recorded-llm.md` in `backend/src/arial/adapters/llm/recorded.py` (FR-103, FR-105, research R1)
- [ ] T036 Implement `GeminiLLM` (PDF inline, temperature 0, response schema, model from `ARIAL_MODEL`, returns the model version reported by the API for `data-model.md` `audit_events.model_version`, refuses to start without credentials) with tests using a fake transport in `backend/src/arial/adapters/llm/gemini.py` and `backend/tests/unit/adapters/test_gemini.py` (research R2)

**Checkpoint**: Domain rules pass against every fixture; platform and adapters are ready.

---

## Phase 3: User Story 1 - Pick a package from the intake queue (Priority: P1) 🎯 MVP

**Goal**: The queue lists six packages; starting one creates an intake with its files (US-21).

**Independent Test**: As the ops analyst, start Tonto Basin Timber Co.; an intake exists with all
five files and the package shows as in progress.

### Tests for User Story 1

- [ ] T037 [P] [US1] Integration tests: queue lists six packages newest first with borrower, loan number, principal, PDF count (C shows 6), received, source and note; start creates an intake with all files; a started or activated package cannot start again (409); the response holds no flag or problem hints, in `backend/tests/integration/test_intake_queue.py` (US-21, FR-113)

### Implementation for User Story 1

- [ ] T038 [US1] Implement `start_from_queue` in `backend/src/arial/application/intake_service.py` (copies files into the document store, records `data-model.md` `intakes.queue_key`, audits `INTAKE_STARTED` and `DOCUMENT_UPLOADED`) (US-21, FR-113, FR-901)
- [ ] T039 [US1] Implement `GET /intake-queue` and `POST /intake-queue/{key}/start` in `backend/src/arial/api/routes/intake_queue.py` (US-21, FR-113)
- [ ] T040 [US1] Run `make docs` and `pnpm gen:api`; implement the typed client in `frontend/src/api/client.ts` and the queue page (table, Start intake, status or loan link per package) in `frontend/src/features/intake/QueuePage.tsx` with a Vitest test in `frontend/src/features/intake/QueuePage.test.tsx` (US-21)

**Checkpoint**: The queue works end to end.

---

## Phase 4: User Story 2 - Upload a package and check it is complete (Priority: P1)

**Goal**: Upload, submit, classify, check completeness, add late files (US-01, US-02).

**Independent Test**: Start Verde Canyon Foods Co. and submit; it stops at `INCOMPLETE` naming the
guaranty; adding the late guaranty and resubmitting classifies only that file.

### Tests for User Story 2

- [ ] T041 [P] [US2] Integration tests for uploads: 1 to 20 PDFs accepted; not-a-PDF, over 25 MB, 21st file and duplicate each rejected with a reason while others are kept, in `backend/tests/integration/test_uploads.py` (US-01, FR-101, FR-102)
- [ ] T042 [P] [US2] Integration tests for submit: per-document states; Loan C reaches `INCOMPLETE` with the exact message; late files are listed only after the first submission; adding them and resubmitting classifies only the new file; a low classification pauses at `CLASSIFICATION_REVIEW` until the type is confirmed or changed; two documents of the same required type raise `DUPLICATE_REQUIRED_TYPE` for the analyst to confirm; a file with no recording fails and Retry reruns only it, in `backend/tests/integration/test_submit.py` (US-02, FR-103, FR-104, FR-114, BR-101, BR-102, NFR-08)

### Implementation for User Story 2

- [ ] T043 [US2] Implement create intake, the `DUPLICATE_REQUIRED_TYPE` document flag, upload (PDF signature and page count check, size limit, duplicate check on `data-model.md` `documents.sha256`), submit, background processing, retry, late files and confirm-type in `backend/src/arial/application/intake_service.py`, audited with model and prompt version for agent runs (US-01, US-02, FR-101 to FR-104, FR-114, FR-901, research R4)
- [ ] T044 [US2] Implement `POST /intakes`, `GET /intakes/{id}`, `POST /intakes/{id}/documents`, `/submit`, `/retry`, `/late-files` and `PATCH /intakes/{id}/documents/{document_id}` in `backend/src/arial/api/routes/intakes.py`, plus `GET /documents/{id}/file` and `/pages/{n}` in `backend/src/arial/api/routes/documents.py` (US-01, US-02)
- [ ] T045 [US2] Implement the intake page (upload one file per request, document list with type, confidence and progress, completeness messages, late-arriving files with one Add action, Submit and Retry, polling while processing) in `frontend/src/features/intake/IntakePage.tsx` with a Vitest test (US-01, US-02, FR-114)

**Checkpoint**: Intakes reach `DATA_REVIEW` or `INCOMPLETE` correctly.

---

## Phase 5: User Story 3 - Review extracted data by exception (Priority: P1)

**Goal**: Flagged fields first, source page beside them, confirm, correct or accept (US-03).

**Independent Test**: Loan C's Data Review shows exactly two flags; each opens its page with the
text highlighted; resolving both enables activation.

### Tests for User Story 3

- [ ] T046 [P] [US3] Integration tests: extraction stores value, original value, confidence, page and source text; fields are listed flagged first with highlight boxes; correcting keeps the original and re-runs checks (M's correction clears its flag, O's too); accept requires a reason; UNSUPPORTED cannot be confirmed or accepted (N); every resolution is audited, in `backend/tests/integration/test_review.py` (US-03, FR-105 to FR-109, BR-104)

### Implementation for User Story 3

- [ ] T047 [US3] Implement extraction storage with the source-text check (research R3) and flag persistence, and `resolve_flag` (confirm, correct, accept) with check re-runs, in `backend/src/arial/application/intake_service.py`, using `data-model.md` `extracted_fields.original_value` and `flags.resolution`, `flags.reason` (US-03, FR-105 to FR-108, FR-901)
- [ ] T048 [US3] Implement `GET /intakes/{id}/fields` and `POST /intakes/{id}/flags/{flag_id}/resolve` in `backend/src/arial/api/routes/intakes.py` (US-03, FR-107, FR-108)
- [ ] T049 [US3] Implement the Data Review page (flag list first with reasons, all fields below, page viewer with highlight boxes scaled over the page image, Confirm, Correct and Accept-with-reason forms, Activate disabled while any flag is open) in `frontend/src/features/intake/ReviewPage.tsx`, `PageViewer.tsx` and `ResolveForm.tsx` with Vitest tests (US-03, FR-107, FR-109)

**Checkpoint**: Every queue package can be reviewed as 04 section 6 describes.

---

## Phase 6: User Story 4 - Activate the loan (Priority: P1)

**Goal**: A reviewed intake becomes an `ACTIVE` loan with schedule, contacts and ledger link (US-04).

**Independent Test**: Activate Loan C; loan 4100-0117 is `ACTIVE`, its schedule matches the
fixture, and its ledger is linked.

### Tests for User Story 4

- [ ] T050 [P] [US4] Integration tests: activation blocked with any open flag (409); creates the loan, contacts and document links; schedule matches the fixture; ledger linked, or "No payment data" when the ledger has no entry; duplicate loan number refused (FR-111); two concurrent activations create one loan; stage evaluation is `PENDING`; Pinal Agritech LLC (N) cannot be activated by any route or role; declining needs a reason, sets `DECLINED`, is audited and frees the queue package, in `backend/tests/integration/test_activation.py` (US-04, FR-109 to FR-111, SC-004, Constitution I)

### Implementation for User Story 4

- [ ] T051 [US4] Implement `decline` (reason required; `data-model.md` `intakes.decline_reason`; audit `INTAKE_DECLINED`) and `activate` (row lock, open-flag check, `NoteTerms`, contacts per data-model.md `contacts.role`, ledger link, `data-model.md` `loans.stage_evaluation` = `PENDING`, audit `LOAN_ACTIVATED`) in `backend/src/arial/application/intake_service.py`, and the loan summary with computed schedule in `backend/src/arial/application/loan_service.py` (US-04, FR-109 to FR-111, BR-201)
- [ ] T052 [US4] Implement `POST /intakes/{id}/activate` and `POST /intakes/{id}/decline` in `backend/src/arial/api/routes/intakes.py`, and `GET /loans` and `GET /loans/{id}` in `backend/src/arial/api/routes/loans.py` (US-04, FR-110)
- [ ] T053 [US4] Add Decline with a required reason to the Data Review and intake pages, and implement the minimal loans list and loan summary page (key terms, contacts, documents, schedule table with principal and interest percents, ledger link or "No payment data" warning) in `frontend/src/features/loans/LoansPage.tsx` and `LoanSummaryPage.tsx` with Vitest tests; money shown from strings only (US-04, Constitution II)

**Checkpoint**: The P1 stories deliver the full intake demo (steps 2 to 5).

---

## Phase 7: User Story 5 - Roles, demo user switcher and as-of date (Priority: P2)

**Goal**: The header switches users and sets the shared as-of date; the API enforces roles.

**Independent Test**: As the RM, starting an intake is refused; as the ops analyst it works;
changing the as-of date updates the header for everyone.

### Tests for User Story 5

- [ ] T054 [P] [US5] Integration test that calls every F1 route as every role and as no user, and asserts 200/201/202, 401 or 403 exactly as `contracts/permissions.md`; demo-only routes return 404 with demo mode off, in `backend/tests/integration/test_permissions.py` (FR-903, FR-905, SC-005)
- [ ] T055 [P] [US5] Integration tests for `GET /me`, `GET` and `PUT /system/as-of` (any role, demo only, audited, applies to every user) in `backend/tests/integration/test_system.py` (FR-904, FR-905)

### Implementation for User Story 5

- [ ] T056 [US5] Implement `GET /me` in `backend/src/arial/api/routes/users.py` and `PUT /system/as-of` in `backend/src/arial/api/routes/system.py` via `backend/src/arial/application/system_service.py` (FR-904, FR-905)
- [ ] T057 [US5] Implement the header (as-of display and date control, user switcher defaulting to Marcus Oyelaran, both hidden outside demo mode), the acting-user context that sets `X-User-Id`, routes, and role-aware actions (hide what the role cannot do) in `frontend/src/app/` with Vitest tests (FR-903 to FR-905, Constitution IX)

---

## Phase 8: User Story 6 - See the audit history (Priority: P2)

**Goal**: A per-loan, time-ordered audit timeline with JSON export (US-05).

**Independent Test**: After activating Loan C, the auditor sees every intake step in order and can
export it.

### Tests for User Story 6

- [ ] T058 [P] [US6] Integration tests: Loan C's timeline holds every intake step in order with actor, time, action, input and output references; agent events carry model and prompt version; export returns the same events as a JSON download; ops analyst and RM get 403, in `backend/tests/integration/test_audit_timeline.py` (US-05, FR-901, FR-902, SC-006)

### Implementation for User Story 6

- [ ] T059 [US6] Implement `GET /loans/{id}/audit` and `/audit/export` (events by loan or by the loan's intake, ordered by `data-model.md` `audit_events.id`) in `backend/src/arial/api/routes/audit.py` (US-05, FR-902)
- [ ] T060 [US6] Implement the audit timeline tab and export button on the loan summary in `frontend/src/features/audit/AuditTimeline.tsx` with a Vitest test (US-05)

---

## Phase 9: User Story 7 - Seeded portfolio loaded through intake (Priority: P2)

**Goal**: A reset leaves ten active seeded loans, each with a full audit history (04 section 5).

**Independent Test**: After `make reset`, loans A, B, D to K are `ACTIVE` with schedules matching
their fixtures, and the six queue packages are waiting.

### Tests for User Story 7

- [ ] T061 [P] [US7] Integration tests: seeding activates ten loans with actor `seed` on every event; schedules match fixtures; running it twice adds no loans or events; the six queue packages stay `WAITING`, in `backend/tests/integration/test_seed_portfolio.py` (SC-007)

### Implementation for User Story 7

- [ ] T062 [US7] Extend `backend/src/arial/seed/loader.py` and `backend/src/arial/seed/__main__.py` to run each seeded package through `intake_service` synchronously with `RecordedLLM` as actor `seed`, resolving any flag with "Seed data", skipping existing loan numbers (research R12)

---

## Phase 10: Polish & Cross-Cutting Concerns

- [ ] T063 [P] Playwright demo steps 2 to 5 (Loan C, asserting each recorded-mode processing run finishes within 5 seconds) and 18 and 19 (M, N, including declining N with a reason) in `frontend/e2e/intake-c.spec.ts` and `frontend/e2e/intake-m-n.spec.ts`, and permission refusals in `frontend/e2e/permissions.spec.ts` (Constitution workflow gates, plan performance goal; NFR-01 live timing is the manual quickstart section 7)
- [ ] T064 [P] axe accessibility checks on the queue, intake, Data Review and loan pages in `frontend/e2e/a11y.spec.ts` (NFR-07)
- [ ] T065 Add a CI step that fails if `docs/openapi.json` or `frontend/src/api/schema.d.ts` is stale, and raise the domain coverage gate to 95% for `arial.domain` in `.github/workflows/ci.yml` and `backend/pyproject.toml` (research R9, 05 section 6)
- [ ] T066 [P] Update `docs/architecture.md`, `docs/demo-runbook.md` (intake steps and recovery), `README.md` status table and `CHANGELOG.md` for F1
- [ ] T067 Run `specs/002-doc-intake-activation/quickstart.md` sections 1 to 6 on a fresh `make reset`, record results there, and map every FR, BR and US in scope to its test (SC-001 to SC-008)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none.
- **Foundational (Phase 2)**: after Setup. Domain tasks (T005 to T017) first, then platform (T018 to
  T025), then adapters (T026 to T036). Blocks every story.
- **US1 (Phase 3)**: after Phase 2.
- **US2 (Phase 4)**: after US1 (intakes are created from the queue in the tests and demo).
- **US3 (Phase 5)**: after US2 (needs extracted fields).
- **US4 (Phase 6)**: after US3 (needs resolved flags).
- **US5 (Phase 7)**: after Phase 2; the backend parts can run beside US1 to US4. The frontend
  header should land before T063.
- **US6 (Phase 8)**: after US4 (needs a loan).
- **US7 (Phase 9)**: after US4.
- **Polish (Phase 10)**: after all stories.

### Within Each Story

Tests first and failing, then service, then API, then UI. Commit after each task or small group.

### Parallel Opportunities

- T005 to T011 (domain tests) in parallel; T015 beside T012 to T014.
- T021, T023 beside T018 to T020; T027 to T033 in parallel once T026 is done.
- US5 backend (T054 to T056) beside US1 to US4.
- T063 and T064 in parallel.

## Parallel Example: Phase 2 domain tests

```text
Task: "Golden schedule tests in backend/tests/unit/domain/test_schedule_golden.py"
Task: "BR-101 tests in backend/tests/unit/domain/test_completeness.py"
Task: "BR-102 to BR-104 tests in backend/tests/unit/domain/test_checks.py"
Task: "Fixture flag tests in backend/tests/unit/domain/test_checks_fixtures.py"
```

## Implementation Strategy

### MVP First

Phase 1, Phase 2, then US1 to US4: the scripted intake of Loan C from the queue to an active loan.
Stop and validate with quickstart section 2.

### Incremental Delivery

1. Phases 1 and 2: rules proven against all sixteen packages.
2. US1 to US4: demo steps 2 to 5, 18 and 19 work.
3. US5: switcher, as-of control and enforced roles.
4. US6: audit timeline and export.
5. US7: seeded portfolio on every reset.
6. Polish: e2e, accessibility, docs.

### Notes

- [P] tasks touch different files and have no unfinished dependencies.
- Every task names the requirement IDs it covers; T067 checks nothing is missed.
- Commit after each task or logical group, with Conventional Commit messages.
