# Feature Specification: F2 Loan 360 Workspace

**Feature Branch**: `003-loan-360`

**Created**: 2026-12-10

**Status**: Draft

**Input**: User description: "F2 Loan 360 workspace from `docs/spec-inputs/02-requirements.md`: US-06 to US-12, FR-201 to FR-212 and BR-201 to BR-208, plus the journey stage as of a date (BR-301) that the portfolio and Loan 360 display. Use `docs/spec-inputs/04-poc-scope-and-demo-data.md` sections 5 and 6 and `fixtures/expected_values_2026-12-15.json` as acceptance examples. Exclude STRETCH and LATER items (US-13, FR-213, FR-214). F2 builds on F1 (specs/002-doc-intake-activation)."

## Context

F1 turns PDFs into active loans with a contractual schedule. F2 makes each loan readable at a
glance: what is owed, what has been paid, how late the borrower is, what it would take to pay the
loan off today, who to call, and a short brief. Every figure is computed by deterministic rules
from the extracted terms, the read-only servicing ledger, and the as-of date (Constitution II and
III). Changing the as-of date changes every figure.

The 04 build order puts the domain engine first: schedule, payment application, delinquency, late
charges, payoff and journey stage are built and proved against the fixtures before any screen.

Requirement IDs are kept as in the source. F2 introduces no new IDs.

## Clarifications

### Session 2026-12-10

Answered from `docs/spec-inputs/` and the fixtures.

- Q: The portfolio and Loan 360 show the journey stage, but stages are listed under F3. Which feature computes the stage? → A: F2 computes the stage as of the as-of date (BR-301), because demo steps 1 and 7 are F2 checkpoints (04 section 9) and every expected value includes it. F3 adds stage history, the timeline and alerts.
- Q: The stage depends on default cases (Loan H pending, Loan I approved), which F4 manages. → A: F2 stores the two seeded default cases from `seed/default_cases.json` read-only so stages are right. F4 adds initiating, approving, rejecting and withdrawing.
- Q: The portfolio shows an open-alert count and Loan 360 shows the date of last contact, which come from F3. → A: F2 shows the columns and fields; they read zero alerts and "No contact recorded" until F3 fills them.
- Q: What is "the next installment" when one is due today? → A: The first installment whose due date is on or after the as-of date. A paid-off loan has none.
- Q: How many days of interest accrue when no installment has fallen due yet (Loan D)? → A: Days since the funding date. Loan D: 14 days from 2026-12-01, accrued 2,446.08 (fixture).
- Q: In recorded mode, where does the loan brief come from? There are no stored brief outputs, and the facts change with the as-of date. → A: A deterministic brief writer composes the points from the facts payload and is audited as the model `template`. Live mode sends the same facts payload to the model. Both outputs pass the same fact check (03 section 6, rule 2).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Figures are right for every seeded loan (BR-201 to BR-208, BR-301) (Priority: P1)

The numbers are the product. Before any screen, the rules produce, for every one of the sixteen
loans as of 2026-12-15, the values in `fixtures/expected_values_2026-12-15.json`: installments due,
DPD and bucket, past-due installments and amounts, late charges assessed, paid and unpaid, late
installments in the last 12 months, outstanding principal, principal repaid and percent, unpaid
scheduled interest, per diem, accrued interest, payoff, next, first and final installments, total
interest and payments, days to maturity, default rate and journey stage.

**Why this priority**: every later screen and every alert and default rule depends on these
figures.

**Independent Test**: run the rules for all sixteen loans with their ledger and terms and compare
every field to the fixture.

**Acceptance Scenarios**:

1. **Given** Loan C as of 2026-12-15, **Then** DPD is 14 (bucket `1-29`), installment 57 is past due, total past due is 9,785.64 (9,319.66 plus an unpaid late charge of 465.98), payoff is 1,092,849.63, the balloon of 1,079,183.97 is due in 76 days and the stage is `EARLY_DELINQUENCY`.
2. **Given** Loan B, **Then** DPD is 105, installments 15 to 18 are past due, total past due is 161,364.38 and the stage is `DEFAULT_REVIEW`.
3. **Given** Loan J, **Then** outstanding principal and payoff are 0.00, there is no next installment, and the stage is `PAID_OFF`.
4. **Given** Loan D, which has no installment due yet, **Then** the stage is `ONBOARDING` and accrued interest covers the 14 days since funding.
5. **Given** a ledger payment dated after the as-of date, **Then** it is ignored (BR-202).
6. **Given** an installment payment larger than its scheduled payment, **Then** the excess is not applied to other installments and the loan shows a data issue (BR-202).

---

### User Story 2 - Portfolio view (US-06) (Priority: P1)

As any user, I want a list of all active loans with their status, so that I can find the ones
that need attention.

- Each row shows borrower, loan number, outstanding principal, journey stage, DPD, the number of open alerts, the next due date, and the RM.
- I can filter by journey stage, RM, and "has open alerts", and sort by any column.
- Selecting a row opens that loan's Loan 360.

**Independent Test**: after a reset, the portfolio lists the ten seeded loans with at least one in
every journey stage, and filtering and sorting work.

**Acceptance Scenarios**:

1. **Given** a fresh demo, **When** any user opens the portfolio, **Then** ten loans are listed and their stages cover `ONBOARDING`, `PERFORMING`, `MATURING`, `EARLY_DELINQUENCY`, `DELINQUENT`, `DEFAULT_REVIEW`, `DEFAULT_PENDING_APPROVAL`, `IN_DEFAULT` and `PAID_OFF` (demo step 1).
2. **Given** the portfolio, **When** the user filters by stage `DELINQUENT`, **Then** only Loans G and K remain.
3. **Given** the portfolio, **When** the user sorts by DPD descending, **Then** Loan I (258) is first.
4. **Given** packages are waiting in the intake queue, **Then** a banner shows how many are ready to intake (demo step 1).

---

### User Story 3 - Loan 360 overview (US-07) (Priority: P1)

As any user, I want one screen that summarises a loan, so that I do not have to open documents or
other systems.

- The header shows borrower, loan number, journey stage, DPD, RM, and the as-of date.
- Key figures show: original principal, outstanding principal, percent of principal repaid, interest rate, next installment (date, amount, principal and interest split), total past due, days to maturity, payoff estimate, and date of last contact.
- A terms panel shows every extracted term. Each term links to its source.
- Panels for collateral, guarantors, insurance, covenants and reporting requirements, prepayment terms, default rate, and events of default show the extracted values with their sources.
- Every figure matches the expected values in `04-poc-scope-and-demo-data.md` for the seed loans.

**Acceptance Scenarios**:

1. **Given** Loan C has been activated, **When** the RM opens its Loan 360, **Then** the header shows `EARLY_DELINQUENCY`, 14 DPD and Dana Whitfield, and the key figures show past due 9,785.64, payoff 1,092,849.63 and the balloon of 1,079,183.97 in 76 days (demo step 7).
2. **Given** any term on the terms panel, **When** the user selects it, **Then** the source document opens at the page with the source text highlighted (FR-203).
3. **Given** the as-of date changes, **Then** every figure on the screen is recomputed and the as-of date shown changes (FR-212).
4. **Given** a loan with no ledger record, **Then** a "No payment data" warning is shown and figures that need payments say so (FR-211).

---

### User Story 4 - Contacts (US-08) (Priority: P2)

As an RM or collections specialist, I want every person and address connected to the loan in one
list, so that I know who to contact and where formal notices go.

- Contacts include: borrower primary and secondary contacts, authorised signers, guarantors, formal notice addresses for borrower and lender, insurance agent, and the bank RM.
- Each contact shows name, role, organisation, email, phone, address where known, and its source document.
- I can edit a contact or add one. The original extracted value is kept and the change is audited.
- Contacts marked as notice addresses are clearly labelled.

**Acceptance Scenarios**:

1. **Given** Loan A, **Then** the contacts are Elena Vasquez (borrower primary), Mark Delgado (secondary, signer), the borrower notice address, Kyle Brandt (insurance agent) and Dana Whitfield (bank RM), each with its source document.
2. **Given** an RM edits Elena Vasquez's phone, **Then** the new phone shows, the extracted phone is still visible as the original, and the audit timeline records who changed what.
3. **Given** a credit officer or auditor, **Then** they can view contacts but not edit or add them.
4. **Given** an email that does not end in `.example`, **Then** the change is refused (Constitution VII).

---

### User Story 5 - Amortization and payment schedule (US-09) (Priority: P1)

As any user, I want the full payment schedule with the principal and interest split of every
payment, so that I understand how the loan pays down.

- The schedule lists every installment with: number, due date, payment, interest, principal, interest percent, principal percent, contractual ending balance, and status.
- Status is one of: `PAID`, `PAID_LATE`, `PAST_DUE`, `PARTIALLY_PAID`, `DUE_TODAY`, `UPCOMING`. Paid installments also show the paid date and the days late.
- A chart shows principal and interest for each payment, together with the remaining balance.
- A balloon installment is labelled.
- Totals show total interest over the life of the loan and total payments.
- I can export the schedule as CSV.
- For the seed loans, the schedule matches the fixtures in `fixtures/` to the cent.

**Acceptance Scenarios**:

1. **Given** Loan C, **When** the RM opens the Schedule tab, **Then** all 60 installments are listed, #50 is `PAID_LATE`, #57 is `PAST_DUE`, #60 is labelled the balloon, and the chart shows interest-heavy payments and the balloon spike (demo step 8).
2. **Given** the CSV export, **Then** it has one row per installment with the same values as the screen.

---

### User Story 6 - Payment history and late payments (US-10) (Priority: P2)

As a collections specialist, I want to see every payment received and every late payment, so that
I can discuss the account accurately.

- Payment history lists each ledger transaction: date, type, amount, and the installment it was applied to.
- A late-payment summary shows the number of late installments in the last 12 months, late charges assessed, late charges paid, and late charges unpaid (BR-204, BR-206).
- Total past due shows unpaid installment amounts and unpaid late charges separately.

**Acceptance Scenarios**:

1. **Given** Loan B, **Then** the summary shows 6 late installments in the last 12 months, late charges assessed 11,257.98, paid 0.00, unpaid 11,257.98, and total past due 150,106.40 plus 11,257.98.

---

### User Story 7 - Payoff estimate (US-11) (Priority: P2)

As an RM, I want an estimate of what it would take to repay the loan today, so that I can answer a
borrower's question quickly.

- The estimate shows its components: outstanding principal, unpaid scheduled interest, interest accrued since the last due date, unpaid late charges, and the total (BR-205).
- It is labelled "Estimate. Confirm with the servicing system before quoting."

**Acceptance Scenarios**:

1. **Given** Loan A, **Then** the components are 4,047,117.99 + 0.00 + 11,410.56 (14 days at 815.04) + 0.00 = 4,058,528.55.

---

### User Story 8 - Loan brief (US-12) (Priority: P2)

As any user, I want a short plain-language summary of the loan, so that I can get up to speed in
under a minute.

- The brief has 5 to 8 points covering structure, people, current status, and what needs attention.
- Every point links to its source: a document, a figure, or an alert.
- All amounts and dates in the brief come from the facts payload (Constitution Article 6).
- The brief is regenerated whenever the as-of date or the loan's data changes.

**Acceptance Scenarios**:

1. **Given** Loan C, **Then** the brief has 5 to 8 points, each with a source link, and every amount and date in it appears in the facts payload.
2. **Given** a point containing an amount or date that is not in the facts payload, **Then** that point is dropped (03 section 6, rule 2).
3. **Given** the as-of date changes, **Then** the next view of the brief is regenerated and audited; viewing again without a change reuses it.

### Edge Cases

- An installment partly paid: status `PARTIALLY_PAID` once its due date has passed; the amount past due is the unpaid part only.
- A payment on the last day of grace is on time; the next day is late (BR-203).
- The final balloon installment never carries a late charge (BR-206).
- A loan whose maturity has passed with principal still outstanding shows negative days to maturity.
- The ledger has no record for the loan: "No payment data" (FR-211); every installment with a due date before the as-of date is past due, and the brief says payment data is missing.
- The facts payload has no open items: the brief still has at least five points.
- The as-of date is before the funding date: no installment is due, the stage is `ONBOARDING`.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-201**: MUST provide a portfolio list with the columns, filters, and sorting in US-06
- **FR-202**: MUST provide a Loan 360 screen with the header, key figures, and panels in US-07
- **FR-203**: MUST link every displayed term to its source document and page
- **FR-204**: MUST provide a contacts list with editing and audit, as in US-08
- **FR-205**: MUST compute and display the schedule using BR-201, with installment status from BR-203
- **FR-206**: MUST show a chart of principal and interest per payment, with the remaining balance
- **FR-207**: MUST export the schedule as CSV
- **FR-208**: MUST show payment history and the late-payment summary from BR-204 and BR-206
- **FR-209**: MUST compute the payoff estimate by BR-205 and label it as an estimate
- **FR-210**: MUST generate the loan brief from a facts payload, with sources on every point
- **FR-211**: MUST show a "No payment data" warning when no ledger match exists
- **FR-212**: MUST show the as-of date on every screen that displays a computed figure

Cross-cutting requirements from F1 continue to apply: FR-901 (contact edits and brief runs are
audited), FR-903 (permissions), FR-904 (as-of date from the clock port).

### Business Rules

All amounts use exact decimals. "Round" means round half up to 0.01.

- **BR-201** Contractual schedule (built in F1, unchanged).
- **BR-202** Payment application. Ledger transactions with an effective date after D are ignored. Each `INSTALLMENT_PAYMENT` is applied to its stated installment: first to that installment's interest, then to its principal. An installment is fully paid once the payments applied to it equal its scheduled payment. Its paid date is the date of the payment that completed it. Each `LATE_CHARGE_PAYMENT` is applied to the late charge of its stated installment. Overpayments are flagged as a data issue and are not applied to other installments.
- **BR-203** Installment status as of date D: `PAID` if fully paid with paid date ≤ due date + grace days; `PAID_LATE` if fully paid with paid date > due date + grace days; `PAST_DUE` if not fully paid, nothing applied, and D > due date; `PARTIALLY_PAID` if something but not all has been applied and D > due date; `DUE_TODAY` if D = due date and not fully paid; `UPCOMING` if D < due date. Days late = paid date − due date.
- **BR-204** Delinquency. An installment is past due when D > its due date and it is not fully paid. DPD = D − the due date of the oldest past-due installment, or 0 if none is past due. Bucket: `CURRENT` (0), `1-29`, `30-59`, `60-89`, `90+`. Amount past due = the sum of (scheduled payment − amount applied) over past-due installments.
- **BR-205** Payoff estimate. Outstanding principal = original principal − all principal applied. Unpaid scheduled interest = the sum of (scheduled interest − interest applied) over installments with due date ≤ D. Per diem = round(outstanding principal × annual rate ÷ 360). Accrued since last due = per diem × (D − the most recent due date ≤ D). Payoff estimate = outstanding principal + unpaid scheduled interest + accrued since last due + unpaid late charges.
- **BR-206** Late charges. A late charge is assessed once for an installment that is not fully paid by its due date + grace days, as of D. Amount = round(late charge percent × scheduled payment). No late charge applies to the final balloon installment. Late installments in the last 12 months = installments with a due date in (D − 365, D] that have a late charge assessed.
- **BR-207** Days to maturity = maturity date − D.
- **BR-208** Default rate = annual rate + default rate increment. In the POC it is displayed only and does not change any calculation.
- **BR-301** (stage as of D only) The journey stage as of D is the first match, top to bottom: `PAID_OFF` (outstanding principal is 0), `IN_DEFAULT` (approved default case), `DEFAULT_PENDING_APPROVAL` (pending default case), `DEFAULT_REVIEW` (DPD ≥ 90), `DELINQUENT` (DPD 30 to 89), `EARLY_DELINQUENCY` (DPD 1 to 29), `MATURING` (days to maturity ≤ 90), `ONBOARDING` (no installment due on or before D), `PERFORMING` (anything else).

### Roles and permissions used in F2

| Action | Ops | RM | Collections | Credit officer | Auditor |
|---|---|---|---|---|---|
| View portfolio, Loan 360, schedule, payments, payoff, brief, contacts | Yes | Yes | Yes | Yes | Yes |
| Edit or add contacts | Yes | Yes | Yes | | |

### Key Entities

- **Loan snapshot**: every computed figure for one loan as of D. Never stored; recomputed on read.
- **Applied installment**: a scheduled installment with the interest, principal and late charge applied to it, paid date, days late, status and late charge assessed.
- **Ledger transaction**: read-only record from the servicing ledger (02 section 10.3).
- **Contact**: as in F1, plus whether it was added by a person, the original extracted values when edited, and who last changed it.
- **Default case (read-only in F2)**: status and the dates it changed, for the stage rule.
- **Loan brief**: 5 to 8 points with source references, the facts it was written from, and which writer produced it.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: For all sixteen loans as of 2026-12-15, every figure in `expected_values_2026-12-15.json` from DPD to stage is reproduced exactly.
- **SC-002**: For all sixteen loans, every schedule row matches its fixture to the cent, with statuses consistent with the ledger.
- **SC-003**: After a reset, the portfolio shows ten loans covering all nine journey stages, and loads in under 2 seconds.
- **SC-004**: Demo steps 1, 7 and 8 can be performed with the values in 04 section 8.
- **SC-005**: Every term on Loan 360 opens its source page; none is shown without a source.
- **SC-006**: Every amount and date in every brief point appears in its facts payload.
- **SC-007**: Contact edits keep the original value and appear on the audit timeline; roles without the edit permission are refused by the API.

## Assumptions

- F1's loans, extracted fields with sources, contacts, users, roles, audit and as-of control exist.
- The servicing ledger is the mock adapter over `seed/ledger/`; it is read-only.
- Insurance, collateral, covenant and similar panels show extracted text; ARIAL does not interpret it.
- Stage history, the timeline, alerts and communications arrive in F3; default actions in F4.
