# Tasks: F3 Journey Stages, Alerts and Outreach

## Phase 1: Domain
- [X] T001 Golden test: open alerts for all sixteen loans equal the fixture, time travel for C and A, AL-09 and AL-10 cases, in `backend/tests/unit/domain/test_alerts_golden.py` (SC-001)
- [X] T002 Implement AL-01 to AL-10 in `backend/src/arial/domain/alerts.py` (BR-302)
- [X] T003 Outreach templates per rule from facts only in `backend/src/arial/domain/outreach.py`; fact check offsets in `domain/factcheck.py` (BR-305)

## Phase 2: Storage
- [X] T004 Migration `0004_alerts` and models: alerts, communications, outreach, loans.activated_on
- [X] T005 Seed communications from `seed/activity.json`, set activation dates, evaluate alerts at seed time

## Phase 3: Services and API
- [X] T006 AlertService: reconcile (open, update, supersede, resolve, reopen, end snooze), work queue, snooze and dismiss with BR-304 limits (FR-303, FR-304, FR-305, FR-310)
- [X] T007 Evaluate on activation, on as-of change, at seed time and on request (FR-303)
- [X] T008 OutreachService: facts, AG-04 draft, check, confirm, send through the mail port, alert actioned; calls and promises (FR-306 to FR-309, FR-311)
- [X] T009 Timeline: stage periods and events (US-14, FR-301, FR-302)
- [X] T010 Routes, schemas and the permission matrix; integration tests `test_alerts.py`, `test_outreach.py`

## Phase 4: Web
- [X] T011 My Work page and navigation for RM and collections (US-15)
- [X] T012 Alert list with reason, recommended action, due date, status; Reach out, Log call, Snooze, Dismiss
- [X] T013 Outreach composer with marked unmatched values, Confirm, Check again, and Send blocked until clean (US-16)
- [X] T014 Call form with promise to pay (US-17); Loan 360 alerts panel and Timeline tab; last contact
- [X] T015 Vitest for My Work and the composer; Playwright for demo steps 6, 9, 10 (mail catcher), 11 and 16, with axe

## Phase 5: Polish
- [X] T016 Docs, OpenAPI regeneration, version 0.4.0
- [X] T017 Quickstart on a fresh reset and traceability
