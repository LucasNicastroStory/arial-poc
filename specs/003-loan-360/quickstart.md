# Quickstart validation: F2 Loan 360 Workspace

Run after `make reset` (as-of 15 Dec 2026, recorded mode). Expected values come from
`docs/spec-inputs/fixtures/expected_values_2026-12-15.json` and 04 sections 6 and 8.

## 1. Portfolio (demo step 1)

1. Open **Portfolio**. Expect ten loans; stages cover all nine; a banner says 6 packages are ready
   to intake.
2. Filter stage `DELINQUENT`: G and K. Sort DPD descending: I (258) first. Filter by RM.

## 2. Loan 360 for Loan C (demo step 7)

1. Activate Loan C (F1 steps), or use any seeded loan for the figures below.
2. Loan C header: `EARLY_DELINQUENCY`, 14 DPD, Dana Whitfield, as of 15 Dec 2026.
3. Key figures: past due 9,785.64; payoff 1,092,849.63; balloon 1,079,183.97 due 2027-03-01, 76
   days to maturity; next installment #58 on 2027-01-01, 9,319.66 (interest 5,851.76, principal
   3,467.90).
4. Select any term: its source page opens with the text highlighted.
5. Brief: 5 to 8 points, each with a source link.

## 3. Schedule (demo step 8)

1. Loan C Schedule tab: 60 rows; #50 `PAID_LATE`; #57 `PAST_DUE`; #60 labelled balloon; chart
   shows interest-heavy bars and the balloon spike. Totals: interest 379,043.91, payments
   1,629,043.91.
2. Export CSV: 60 rows, same values.

## 4. Payments, payoff, contacts

1. Loan B Payments: 6 late in 12 months; late charges 11,257.98 assessed, 0.00 paid, 11,257.98
   unpaid; past due 150,106.40 + 11,257.98 = 161,364.38.
2. Loan A Payoff: 4,047,117.99 + 0.00 + 11,410.56 + 0.00 = 4,058,528.55, labelled an estimate.
3. As Dana Whitfield, edit Elena Vasquez's phone on Loan A: the original stays visible; the
   auditor sees `CONTACT_UPDATED`. As Priya Raman, there is no edit control and the API returns 403.
   An email not ending in `.example` is refused.

## 5. As-of date

1. Set the as-of date to 2027-01-12. Loan C moves to `DELINQUENT` (04 section 6.4); the brief is
   regenerated. Set it back to 2026-12-15.

## 6. Automated checks

- `make test`: golden snapshot tests for all sixteen loans, schedule CSVs, property tests,
  endpoint and permission tests.
- `make e2e`: demo steps 1, 7 and 8 plus earlier F1 flows, with axe checks on the new pages.

## Results, 2026-12-10

Fresh reset, recorded mode, as-of 15 Dec 2026. Sections 1 to 5 driven through the API.
**27 of 27 checks passed.** Portfolio responded in 0.11 s and Loan 360 in 0.02 s.

| Section | Passed | Checks |
|---|---|---|
| 1 Portfolio | 7 of 7 | ten loans; all nine stages; portfolio loads under 2 s (0.11s); queue banner count; filter DELINQUENT = G, K; sort DPD desc: I first; stage, DPD and outstanding match the fixture for all ten |
| 2 Loan C | 7 of 7 | header: stage, DPD, RM, as-of; Loan 360 under 1 s (0.02s); past due, payoff, balloon, days to maturity; next installment #58; every term (66) has a source page; a term's source page renders; brief 5 to 8 points, each sourced, none dropped |
| 3 Schedule | 4 of 4 | 60 rows; #50 PAID_LATE; #57 PAST_DUE; #60 balloon; totals; every row matches the fixture; CSV: 60 rows, same values |
| 4 Payments, payoff, contacts | 6 of 6 | B late summary and past due; A payoff components and label; RM edit keeps original; auditor sees CONTACT_UPDATED; credit officer edit refused; non-.example email refused |
| 5 As-of | 3 of 3 | Loan C DELINQUENT on 2027-01-12; brief regenerated once; as-of restored |

Section 6: backend 329 tests (overall coverage 92%, domain 98%), frontend 22 unit tests, and 11
Playwright tests (demo steps 1, 2 to 5, 7, 8, 18, 19, contact edit, permissions, and axe WCAG 2.1
AA on the portfolio, every Loan 360 tab and the source drawer).

## Traceability

| ID | Tests |
|---|---|
| BR-202 to BR-208 | `unit/domain/test_servicing_golden.py` (all sixteen loans, every fixture value), `test_servicing.py` (edge cases), `test_servicing_properties.py` |
| BR-301 (stage, history) | `test_servicing_golden.py` (stage and history for sixteen loans), `test_stage.py` |
| US-06, FR-201 | `integration/test_loan360.py::test_portfolio_columns_filters_and_sorting`, `portfolio/PortfolioPage.test.tsx`, `loan360.spec.ts` |
| US-07, FR-202, FR-203, FR-212 | `test_loan360.py::test_loan_a_key_figures_and_sourced_panels`, `::test_loan_c_demo_steps_7_and_8_and_time_travel`, `Loan360Page.test.tsx`, `loan360.spec.ts` |
| US-08, FR-204 | `integration/test_contacts.py`, `Loan360Page.test.tsx`, `loan360.spec.ts`, `test_permissions.py` |
| US-09, FR-205 to FR-207 | `test_loan360.py::test_schedule_payments_payoff_and_csv`, `Loan360Page.test.tsx`, `loan360.spec.ts` (CSV download) |
| US-10, FR-208 | `test_loan360.py::test_schedule_payments_payoff_and_csv` (Loan B) |
| US-11, FR-209 | same (Loan A payoff and label) |
| US-12, FR-210 | `unit/domain/test_brief.py`, `test_loan360.py::test_brief_*` |
| FR-211 | `test_loan360.py::test_no_payment_data`, `test_activation.py`, `Loan360Page.test.tsx` |

| Success criterion | Proved by |
|---|---|
| SC-001 every fixture figure | `test_servicing_golden.py` |
| SC-002 schedules to the cent with statuses | `test_schedule_golden.py`, `test_servicing_golden.py`, results section 3 |
| SC-003 ten loans, nine stages, under 2 s | `test_loan360.py`, results section 1 |
| SC-004 demo steps 1, 7, 8 | `loan360.spec.ts`, results sections 1 to 3 |
| SC-005 every term sourced | `test_loan360.py`, results section 2 (66 terms) |
| SC-006 brief values in facts | `test_brief.py`, `test_loan360.py::test_brief_drops_points_with_invented_figures` |
| SC-007 contact edits audited and restricted | `test_contacts.py`, `test_permissions.py`, results section 4 |
