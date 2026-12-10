# Tasks: F2 Loan 360 Workspace

**Input**: [spec.md](./spec.md), [plan.md](./plan.md), [data-model.md](./data-model.md),
[contracts/](./contracts/), [research.md](./research.md), [quickstart.md](./quickstart.md).
Tests come before the code they test. Every task names the requirements it covers.

## Phase 1: Domain engine (User Story 1, BR-202 to BR-208, BR-301)

- [X] T001 [US1] Golden test: snapshot for all sixteen loans equals every field of `expected_values_2026-12-15.json` (except alerts), including stage and stage history, in `backend/tests/unit/domain/test_servicing_golden.py` (SC-001)
- [X] T002 [P] [US1] Unit tests for BR-202 edge cases (payment after D ignored, overpayment issue, partial payment, late-charge overpayment, unknown installment) and BR-203 boundaries (last grace day, due today) in `backend/tests/unit/domain/test_servicing.py`
- [X] T003 [P] [US1] Property tests: applied amounts never exceed scheduled amounts; outstanding + repaid = principal; status set is consistent with paid date in `backend/tests/unit/domain/test_servicing_properties.py`
- [X] T004 [US1] Implement `backend/src/arial/domain/servicing.py` (BR-202 to BR-208)
- [X] T005 [US1] Implement `backend/src/arial/domain/stage.py` (BR-301 stage and history) and stage unit tests in `backend/tests/unit/domain/test_stage.py` (time travel: Loan C on 2027-01-12 is `DELINQUENT`)

## Phase 2: Storage and seeding

- [ ] T006 Models and migration `0003_loan360`: `default_cases`, `loan_briefs`, contact columns, constraints per data-model.md, in `backend/src/arial/adapters/db/models.py` and `backend/migrations/versions/0003_loan360.py`
- [ ] T007 Seed the default cases for H and I (audited as `seed`) in `backend/src/arial/seed/portfolio.py`; integration test in `backend/tests/integration/test_seed_portfolio.py`
- [ ] T008 Add `CONTACT_EDIT` to `backend/src/arial/application/permissions.py` and the route matrix test

## Phase 3: Services and API (User Stories 2 to 7)

- [ ] T009 [US2] [US3] Integration tests for `GET /loans` (filters, sorting, ten loans, all nine stages) and `GET /loans/{id}` (Loan A and C figures, sources on every term, as_of) in `backend/tests/integration/test_loan360.py`
- [ ] T010 [US2] [US3] Loan service: snapshot assembly from loan terms, ledger port, default cases and clock; portfolio rows; Loan 360 view with terms and panels and their sources, in `backend/src/arial/application/loan_service.py`
- [ ] T011 [US5] [US6] [US7] Integration tests for schedule JSON and CSV, payments and payoff (Loans A, B, C) in `backend/tests/integration/test_loan360.py`
- [ ] T012 [US5] [US6] [US7] Routes `GET /loans`, `/loans/{id}`, `/schedule`, `/schedule.csv`, `/payments`, `/payoff` in `backend/src/arial/api/routes/loans.py`, schemas and views
- [ ] T013 [US4] Integration tests for contacts: list, add, edit (original kept, audit before/after), `.example` rule, 403 for credit officer and auditor, in `backend/tests/integration/test_contacts.py`
- [ ] T014 [US4] Contact service and routes `GET/POST /loans/{id}/contacts`, `PATCH /loans/{id}/contacts/{contact_id}`
- [ ] T015 [US3] "No payment data" (FR-211): a loan with no ledger file shows `ledger_found: false`; test with a temporary ledger directory

## Phase 4: Loan brief (User Story 8, FR-210)

- [ ] T016 [US8] Unit tests: facts payload for Loan C; template writer gives 5 to 8 points with sources; fact check drops a point with an unknown amount or date, in `backend/tests/unit/domain/test_brief.py`
- [ ] T017 [US8] Implement facts payload and fact check in `backend/src/arial/domain/brief.py`, `BriefWriter` port, `TemplateBriefWriter`, `GeminiBriefWriter` with prompt `ag03-brief-v1`
- [ ] T018 [US8] Brief service with cache by facts hash and audit on write; `GET /loans/{id}/brief`; integration test that a second read does not re-audit and an as-of change does

## Phase 5: Web app (User Stories 2 to 8)

- [ ] T019 [US2] Portfolio page with filters, sorting, queue banner, row links in `frontend/src/features/portfolio/PortfolioPage.tsx` with Vitest
- [ ] T020 [US3] Loan 360 page: header, key figures with as-of, terms and panels with source links, data issues, no-payment-data warning, brief, in `frontend/src/features/loan360/`
- [ ] T021 [US3] Source drawer reusing the F1 page viewer (FR-203)
- [ ] T022 [US5] Schedule tab: table with status, paid date, days late, balloon label, totals, CSV download, and the SVG chart (FR-206)
- [ ] T023 [US6] [US7] Payments tab with late summary and past-due split; payoff panel with the estimate label
- [ ] T024 [US4] Contacts tab: notice labels, source document, edit and add forms for allowed roles, original values shown
- [ ] T025 Routes and navigation: Portfolio is the home for all roles except the ops analyst (who keeps the intake queue); the F1 loan summary is replaced by Loan 360

## Phase 6: End-to-end and polish

- [ ] T026 Playwright: demo steps 1, 7, 8 (portfolio, Loan C Loan 360, schedule and chart, CSV), contact edit, and axe on the portfolio and Loan 360 tabs in `frontend/e2e/loan360.spec.ts`
- [ ] T027 Regenerate `docs/openapi.json` and the frontend types; docs: architecture, runbook steps 1, 7, 8, README status, CHANGELOG 0.3.0
- [ ] T028 Run quickstart sections 1 to 6 on a fresh reset, record results, map every FR, BR and US to its tests
