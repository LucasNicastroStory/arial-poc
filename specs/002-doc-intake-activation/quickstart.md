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
