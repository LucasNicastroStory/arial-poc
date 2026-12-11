# Tasks: F4 Default Management

## Phase 1: Domain
- [X] T001 Golden test: Loan B evidence and notice equal 04 section 6.2; eligibility cases, in `backend/tests/unit/domain/test_default.py` (BR-401, BR-404, FR-402)
- [X] T002 Implement eligibility, evidence and notice in `backend/src/arial/domain/default.py`
- [X] T003 Suppress AL-03 to AL-06 and AL-09 once approved in `domain/alerts.py`; F3 golden test still 21 of 21 (BR-405)

## Phase 2: Storage and rendering
- [X] T004 Migration `0005_default` and models: `default_cases.evidence`, `notice_document_id`, nullable `documents.intake_id`, the `NOTICE_OF_DEFAULT` type; round trip and `alembic check`
- [X] T005 `NoticeRenderer` port and the WeasyPrint adapter with the footer on every page (FR-403, BR-404)
- [X] T006 Seed: evidence for the seeded H and I cases as of their initiation dates

## Phase 3: Services and API
- [X] T007 DefaultService: preview, initiate, withdraw, decide with maker-checker, notice storage, mark sent; audited and idempotent (FR-401 to FR-408, BR-402, BR-403, BR-405)
- [X] T008 Routes, schemas and the permission matrix; integration tests `backend/tests/integration/test_default.py`

## Phase 4: Web
- [X] T009 Default tab on Loan 360: eligibility, evidence, draft notice, initiate (US-19)
- [X] T010 Default case page: approve or reject (hidden from the initiator), withdraw, mark notice sent, PDF download (US-20)
- [X] T011 Credit officer's My Work and navigation; "Open default case" on AL-10; audit labels
- [X] T012 Vitest `DefaultCasePage.test.tsx`; Playwright `steps-12-17-default.spec.ts` for demo steps 12 to 15 and 17, with axe

## Phase 5: Polish
- [X] T013 Docs (runbook steps 12 to 17, architecture, README, CHANGELOG), OpenAPI regeneration, version 0.5.0
- [X] T014 Quickstart on a fresh reset and traceability
