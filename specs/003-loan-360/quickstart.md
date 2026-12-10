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
