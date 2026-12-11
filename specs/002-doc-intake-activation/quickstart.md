# Quickstart validation: F1 Document Intake and Loan Activation

Run on a clean checkout after F1 is built. Endpoints are in
[contracts/api-f1.openapi.yaml](./contracts/api-f1.openapi.yaml); roles in
[contracts/permissions.md](./contracts/permissions.md). Expected values come from
`docs/spec-inputs/04-poc-scope-and-demo-data.md` sections 5 and 6.

## Prerequisites

- Docker running. `make reset` (fresh data, as-of 15 Dec 2026, recorded mode).
- Web app at <http://localhost:8080>; the header shows "As of 15 Dec 2026" and the acting user
  Marcus Oyelaran (ops analyst).

## 1. Seeded portfolio (User Story 7)

1. Open Loans. Expect ten active loans: A, B, D, E, F, G, H, I, J, K.
2. Open any one and compare its schedule with `docs/spec-inputs/fixtures/expected_schedule_loan_<key>.csv`
   (automated in the golden tests; spot-check one row by eye).
3. `make seed` again. Expect still ten loans and no new audit entries.

## 2. Queue and Loan C, the scripted intake (User Stories 1 to 4; demo steps 2 to 5)

1. Open the intake queue. Expect six packages newest first; Verde Canyon Foods Co. shows 6 PDFs,
   2026-12-14, Closing team (Tempe), "Guaranty to follow from borrower counsel". No problem hints.
2. Start Verde Canyon Foods Co., then Submit. Expect per-document progress, then `INCOMPLETE` with
   "Loan agreement names Okafor Family Holdings LLC as guarantor. No guaranty found."
3. Add the late-arriving guaranty (one action) and resubmit. Expect only the guaranty to be
   classified, then `DATA_REVIEW`.
4. Data Review: exactly two flags, listed first.
   - Grace period, 10 days, confidence 0.84 (BR-102). Selecting it shows note page 2 with the
     small-print clause highlighted.
   - Insured name "Verde Canyon Food Company" (BR-103(f)), shown on the insurance certificate.
5. Try Activate. Expect it disabled (and a 409 from the API).
6. Confirm 10 days. Accept the insured name with the reason "Same entity, trade name variant".
   Activate. Expect loan 4100-0117 `ACTIVE`; installments 1 to 59 of 9,319.66 and installment 60
   of 1,079,183.97 due 2027-03-01; ledger linked; stage evaluation pending (F3).
7. Back on the queue, Verde Canyon Foods Co. links to its loan and cannot be started again.

## 3. Other queue packages (SC-002)

| Package | Expect in Data Review | Action | Result |
|---|---|---|---|
| Tonto Basin Timber Co. (L) | No flags | Activate | Active |
| Superstition Brewing Company (M) | One flag: stated installment 16,458.23 vs computed 16,548.23 | Correct to 16,548.23 | Flag clears; activate |
| Pinal Agritech LLC (N) | Two `UNSUPPORTED` flags: rate type, day count | Try confirm or accept, then Decline with a reason | Confirm and accept not offered; Activate stays disabled; Decline without a reason is refused, with one it ends at `DECLINED` and the package waits again |
| Cave Creek Fitness Clubs Inc. (O) | One flag: agreement loan amount 1,250,000.00 vs note principal 1,150,000.00 | Correct the agreement amount to 1,150,000.00 | Flag clears; activate |
| Salt River Print Works Inc. (P) | No flags | Activate | Active |

## 4. Upload path and edge cases (User Story 2)

1. New intake, upload a `.txt` file renamed to `.pdf`. Expect "Not a PDF"; other files kept.
2. Upload a 26 MB PDF. Expect "Over 25 MB".
3. Upload the same PDF twice. Expect "Duplicate of a file already in this intake".
4. Upload `seed/pdf/A/Copperline_Promissory_Note.pdf` and the rest of package A. Submit. Expect
   classification from the recordings, then activation refused at the end because 4100-0231
   already exists (FR-111).
5. Upload any other PDF in recorded mode. Expect it marked failed: "No recorded output for this
   file in recorded mode"; Retry is offered.

## 5. Roles, as-of, audit (User Stories 5 and 6)

1. Switch to Dana Whitfield (RM). Expect no intake queue in the menu; direct API calls to the queue or an intake return 403, while loan summaries open.
2. Change the as-of date to 2027-01-12. Expect the header to update for every user; switch back to
   2026-12-15.
3. Switch to Samuel Achterberg (auditor). Open loan 4100-0117, Audit. Expect every step from
   section 2 in order: intake started, documents uploaded, AG-01 and AG-02 runs (model `recorded`,
   prompt versions), completeness, late file added, flags raised and resolved with reasons, loan
   activated. Export downloads the same events as JSON.
4. As the ops analyst, expect no Audit tab, and a 403 from the audit API.

## 6. Automated checks

- `make test`: domain golden tests for all sixteen schedules, BR-101 to BR-104 unit tests, the
  permission matrix for every route and role, audit immutability, idempotency, seeding twice.
- `make e2e` (demo running): Loan C end to end, M and N, permission refusals, axe checks on the
  queue, intake, Data Review and loan pages.

## 7. Live mode rehearsal (manual, needs credentials)

Set `ARIAL_LLM_MODE=live`, `ARIAL_MODEL` and Google Cloud credentials in `.env`, then `make demo`.
Start Tonto Basin Timber Co. Expect classification and extraction from the model within 3 minutes
(NFR-01), every field's source text found on its page, and audit entries naming the model.
Not run in CI.

## Results, 2026-12-10

Run on a fresh `docker compose down -v` and `up` (the same as `make reset`), recorded mode, as-of
15 Dec 2026. Sections 1 to 5 were driven through the API with every expectation above checked in
code; the browser side of sections 2, 3 and 5 is covered by the Playwright tests in section 6.
**59 of 59 checks passed.**

| Section | Passed | Checks |
|---|---|---|
| 1 Seeded portfolio | 5 of 5 | ten active loans A, B, D to K; all ACTIVE; every schedule row of the 10 seeded loans equals its fixture CSV (660 rows); make seed again: still ten loans; make seed again: no new audit entries |
| 2 Loan C | 19 of 19 | six packages; newest first; Verde Canyon row; no problem hints in the queue row; submit -> INCOMPLETE (0.8s); incomplete message names the guarantor; late file added; resubmit -> DATA_REVIEW; exactly two flags; grace period 10 days, 0.84, note page 2, highlighted; insured name on the insurance certificate; activate refused while flags open; activate after resolving; loan 4100-0117 ACTIVE, ledger linked; installments 1-59 are 9,319.66; installment 60 is 1,079,183.97 due 2027-03-01; stage evaluation pending (F3); queue row links to the loan; cannot start again |
| 3 Queue packages | 16 of 16 | L: no flags; L: activates; M: one INSTALLMENT_MISMATCH at 16458.23; M: flag clears and activates; N: two UNSUPPORTED (rate type, day count); N: only CORRECT allowed; N: confirm and accept refused; N: activate refused; N: decline without reason refused; N: decline with reason -> DECLINED; N: package waits again; O: one AMOUNT_MISMATCH 1250000.00; O: flag clears and activates; P: no flags; P: activates; portfolio now 15 loans (10 + C, L, M, O, P) |
| 4 Upload path | 7 of 7 | txt renamed .pdf refused: Not a PDF; 26 MB refused: over 25 MB; duplicate refused; package A classified from recordings; activation refused: 4100-0231 already exists (FR-111); unknown PDF fails with no recording; retry offered; retry accepted |
| 5 Roles, as-of, audit | 12 of 12 | RM menu has no intake queue (no INTAKE_READ); RM: queue API 403; RM: intake API 403; RM: loan summary opens; as-of change seen by every user; as-of switched back; agent runs: 7 AG-01 + extraction runs, model 'recorded', prompt versions; audit is in time order; accepted flag reason recorded; export = same events as JSON; credit officer can read audit; ops analyst: audit API 403 |

Section 6: `make test` passed (backend 233 tests, overall coverage 91%, domain 98% against a 95%
gate; frontend 16 tests). `make e2e` passed 8 of 8: Loan C end to end with both recorded-mode runs
under 5 seconds, M, N, two permission tests, two shell tests, and axe WCAG 2.1 AA on the queue,
intake, Data Review and loan pages.

Section 7 (live mode) was not run: it needs Google Cloud credentials. It stays a manual rehearsal
step before the client demo.

Notes:

- Flags raised by the checks are recorded in the `CHECKS_RUN` audit event (its `open_flags`), and
  each resolution as `FLAG_RESOLVED` with its reason. There is no separate event per raised flag;
  the timeline still reconstructs every step in order (SC-006).
- Any role can change the as-of date, in demo mode only, as `contracts/permissions.md` specifies.
- Upload edge cases (section 4) were checked through the API and the integration tests, not by
  clicking through the browser.

## Traceability

Every requirement in scope, the tests that prove it, and the success criteria it supports. Paths
are relative to `backend/tests/` (pytest), `frontend/src/` (Vitest) or `frontend/e2e/` (Playwright).

| ID | Requirement (short) | Tests |
|---|---|---|
| US-21, FR-113 | Pick a package from the queue | `integration/test_intake_queue.py`, `features/intake/QueuePage.test.tsx`, `intake-c.spec.ts` |
| US-01, FR-101 | 1 to 20 PDFs, 25 MB each | `integration/test_uploads.py` |
| FR-102 | SHA-256, reject duplicates | `integration/test_uploads.py` |
| US-02, FR-103 | Classify each document | `unit/agents/test_agents.py`, `integration/test_submit.py` |
| FR-104, BR-101 | Completeness, stop at INCOMPLETE | `unit/domain/test_completeness.py`, `unit/domain/test_checks_fixtures.py`, `integration/test_submit.py`, `intake-c.spec.ts` |
| FR-114 | Add late-arriving files | `integration/test_submit.py`, `intake-c.spec.ts` |
| FR-105 | Extract fields with source text and page | `unit/agents/test_agents.py`, `integration/test_review.py` |
| FR-106, BR-103 | Cross-document consistency checks | `unit/domain/test_checks.py`, `unit/domain/test_names.py`, `unit/domain/test_checks_fixtures.py` |
| BR-102 | Confidence thresholds | `unit/domain/test_checks.py`, `integration/test_review.py`, `features/intake/IntakePage.test.tsx` |
| BR-104 | Unsupported terms | `unit/domain/test_checks.py`, `integration/test_review.py`, `intake-m-n.spec.ts` |
| US-03, FR-107 | Flagged first, source page beside the field | `unit/adapters/test_pages.py`, `integration/test_review.py`, `features/intake/ReviewPage.test.tsx`, `intake-c.spec.ts` |
| FR-108 | Keep the original value on correction | `integration/test_review.py` (M correction), `features/intake/ReviewPage.test.tsx` |
| FR-109 | Block activation while flags are open | `integration/test_review.py`, `integration/test_activation.py`, `intake-c.spec.ts`, `intake-m-n.spec.ts` |
| US-04, FR-110, BR-201 | Schedule at activation, ledger link | `unit/domain/test_schedule_golden.py`, `unit/domain/test_schedule_properties.py`, `integration/test_activation.py`, `contract/test_ledger_adapter.py`, `features/loans/LoanSummaryPage.test.tsx` |
| FR-111 | Reject a duplicate loan number | `integration/test_activation.py` |
| US-05, FR-901 | Append-only audit for every action | `integration/test_audit_immutable.py`, `integration/test_audit_timeline.py`, `integration/test_review.py` |
| FR-902 | Audit timeline and JSON export | `integration/test_audit_timeline.py`, `permissions.spec.ts` |
| FR-903 | Permissions enforced in the API | `integration/test_permissions.py` (every route and role), `permissions.spec.ts` |
| FR-904 | As-of date from the clock port | `integration/test_system.py`, `integration/test_health.py` |
| FR-905 | Demo user switcher, demo mode only | `integration/test_system.py`, `integration/test_permissions.py`, `app/Shell.test.tsx` |
| NFR-07 | WCAG 2.1 AA | `a11y.spec.ts` |
| Platform | Idempotent POSTs | `integration/test_idempotency.py` |
| US-7 | Seeded portfolio through intake | `integration/test_seed_portfolio.py` |

| Success criterion | Proved by |
|---|---|
| SC-001 Loan C taken from queue to active | `intake-c.spec.ts` (with 5-second recorded-mode timing); results section 2 |
| SC-002 Flags match the expected review items for all six packages | `unit/domain/test_checks_fixtures.py`, `integration/test_review.py`; results section 3 |
| SC-003 Schedules match the expected files | `unit/domain/test_schedule_golden.py` (all sixteen); results section 1 (660 rows of the ten seeded loans) |
| SC-004 Pinal Agritech cannot be activated | `integration/test_activation.py`, `intake-m-n.spec.ts`; results section 3 |
| SC-005 Every restricted action refused for every role without it | `integration/test_permissions.py`, `permissions.spec.ts`; results section 5 |
| SC-006 Audit export reconstructs the intake in order | `integration/test_audit_timeline.py`; results section 5 |
| SC-007 Reset gives ten active loans and six waiting packages | `integration/test_seed_portfolio.py`, `shell.spec.ts`; results sections 1 and 2 |
| SC-008 No field keyed by hand to activate | `integration/test_seed_portfolio.py` (ten loans with no edits), `integration/test_review.py`; results sections 2 and 3 (only confirmations, two corrections and one accepted reason) |
