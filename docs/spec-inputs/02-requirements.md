# ARIAL Requirements

Functional and business requirements for ARIAL. This file covers **what** the system does and **why**. Technology choices are in `03-architecture.md`.

All content is fictional and was written for a proof of concept.

---

## 1. Overview

| Item | Detail |
|---|---|
| Name | ARIAL |
| One-line description | Turns a commercial loan's origination PDFs into a single loan workspace with terms, contacts, payment schedule, delinquency, journey stage, and required reach-outs, and lets users act from the same place |
| Line of business | Commercial lending, C&I term loans |
| Primary users | Loan operations, relationship managers, collections, credit officers, audit |
| Claimed value | $405MM over 5 years. This was claimed for the original, broader scope (intake to booking). It has not been validated and may not apply to this scope |
| Maturity | Not stated. Treated as concept stage |

## 2. Problem statement

After a commercial loan closes, everything that matters for servicing it is spread across separate places:

1. Terms, contacts, notice addresses, guarantors, insurance, and late-charge provisions live in PDFs: the note, the loan agreement, the guaranty, and certificates.
2. Payment history lives in the servicing system.
3. Reach-outs happen by email and phone and are tracked, if they are tracked at all, in personal notes or spreadsheets.

As a result, relationship managers miss renewal and insurance conversations, collections escalate late, and when a default decision is finally made, nobody can easily evidence what the loan documents said, what was owed, and who was contacted when.

## 3. Goals and non-goals

### Goals

- G1. Build a complete, sourced loan record from origination PDFs without manual re-keying.
- G2. Give every role one place to see a loan's terms, people, schedule, payments, and status.
- G3. Surface the reach-outs each loan needs today, by role, before they are missed.
- G4. Let users act on those reach-outs and on delinquency from the same place, with every action recorded.
- G5. Make default initiation a controlled, evidenced, two-person decision.

### Non-goals

- NG1. Origination, underwriting, or credit decisions.
- NG2. Posting payments or acting as the system of record for balances.
- NG3. Booking to or writing back to Loan IQ or any other servicing system.
- NG4. Sending real communications to real borrowers.
- NG5. Acceleration, collections litigation, or any other legal enforcement.
- NG6. Consumer loans, variable-rate loans, revolvers, syndicated deals, and commercial real estate.

## 4. Success measures

Baselines and targets below are illustrative placeholders for the demo story.

| ID | Measure | Illustrative baseline | Illustrative target |
|---|---|---|---|
| SM-1 | Time to assemble a complete view of a loan from its documents | 2 to 3 hours | Under 10 minutes, including human review |
| SM-2 | Required reach-outs missed or made late | Not measured | Every reach-out is tracked with an owner and a due date |
| SM-3 | Days from 90 days past due to a documented default decision | 20+ days | Under 5 days |
| SM-4 | Borrower communications logged against the loan | Partial | 100% of communications sent from ARIAL |
| SM-5 | Fields keyed by hand into the loan record | About 80 | 0 keyed, all reviewed |

`[NEEDS CLARIFICATION]` Whether the $405MM claim should be restated for this scope or left out of the demo.

## 5. Personas

| ID | Persona | Role key | What they do in ARIAL | Key need |
|---|---|---|---|---|
| P1 | Loan Operations Analyst | `ops_analyst` | Uploads loan packages and resolves flagged data | Fix only what is uncertain, with the source in view |
| P2 | Relationship Manager | `rm` | Owns borrower relationships, renewal, insurance, and courtesy reach-outs | Know which of their loans need a conversation this week, and why |
| P3 | Collections Specialist | `collections` | Works delinquent loans and initiates default | See exactly what is owed and what has been tried |
| P4 | Credit Officer | `credit_officer` | Approves or rejects default initiation | Confirm the evidence before approving |
| P5 | Auditor | `auditor` | Reviews what happened on any loan | A full, tamper-evident history |

## 6. Key concepts

| Term | Meaning in ARIAL |
|---|---|
| Loan package | The set of origination PDFs uploaded for one loan |
| Installment | One scheduled payment, numbered from 1 |
| Contractual schedule | The installments computed from the note's terms, assuming every payment is made on time |
| Servicing ledger | The external record of payments actually received. It is mocked in the POC |
| Days past due (DPD) | Calendar days between the as-of date and the due date of the oldest installment that has not been fully paid |
| Grace period | Days after a due date before a late charge applies, as stated in the note |
| Late charge | A fee assessed on an installment that is not fully paid by the end of its grace period |
| Balloon | A final payment that repays the remaining principal when the term is shorter than the amortization period |
| Payoff estimate | ARIAL's estimate of the total needed to repay the loan on the as-of date |
| Journey stage | Where the loan is in its servicing life, derived from its data (section 12.3) |
| Alert | A required reach-out or action generated by a rule (section 12.4) |
| Outreach | A communication sent or logged from ARIAL, such as an email or a call |
| Default case | The record of a default initiation, from submission through approval or rejection |
| As-of date | The date ARIAL treats as "today" for every calculation |

## 7. Feature map

The build is split into four features. Run each through the spec workflow in order. Each feature depends on the ones before it.

| Feature | Name | User stories | Outcome |
|---|---|---|---|
| F1 | Document intake and loan activation | US-01 to US-05, US-21 | PDFs become a reviewed, active loan record. Platform foundations (roles, audit, clock) exist |
| F2 | Loan 360 workspace | US-06 to US-13 | One screen per loan, plus a portfolio list |
| F3 | Journey stages, alerts, and outreach | US-14 to US-18 | ARIAL tells each role what to do and lets them do it |
| F4 | Default management | US-19 to US-20 | A controlled two-person default initiation with a generated notice |

## 8. User stories

### F1: Document intake and loan activation

#### US-01: Upload a loan package `[POC]`

As a Loan Operations Analyst, I want to upload all of a loan's origination PDFs at once, so that ARIAL can build the loan record.

- Given I am an ops analyst, when I create a new loan intake and upload 1 to 20 PDFs, then an intake is created with status `UPLOADED` and every file is listed.
- When I submit the intake, then classification starts and I can see progress for each document.
- Given a file that is not a PDF, or one over 25 MB, then it is rejected with a reason and the other files are kept.

#### US-21: Pick a package from the intake queue `[POC]`

As a Loan Operations Analyst, I want to see the loan packages waiting for intake and choose which one to start, so that I can work the queue in the order that suits the day.

- The intake queue lists each waiting package with borrower, loan number, principal, number of PDFs, date received and source.
- When I choose "Start intake" on a package, an intake is created with all of that package's files uploaded, and the package shows as in progress.
- A package already started shows its intake status, and an activated package links to its loan. Neither can be started a second time.
- Files that arrive after the rest of the package, such as a late guaranty, are shown on that package's intake and can be added with one action.
- The queue does not reveal which packages contain problems.

#### US-02: See whether the package is complete `[POC]`

As a Loan Operations Analyst, I want to know straight away whether any required document is missing, so that I can request it before going further.

- When classification finishes, then each document shows its detected type and a confidence score.
- Given the rules in BR-101, when a required document is missing, then the intake status is `INCOMPLETE` and each missing document is named.
- When I add the missing files and resubmit, then only the new files are classified.
- Given a classification below the threshold in BR-102, then I can confirm or change the document type before extraction runs.

#### US-03: Review extracted data by exception `[POC]`

As a Loan Operations Analyst, I want to see only the fields that need my attention, with the source page beside them, so that review is quick.

- Given an intake in `DATA_REVIEW`, when I open it, then fields that are low-confidence (BR-102), inconsistent (BR-103), or unsupported (BR-104) are listed first, each with its reason.
- When I select any field, then the source document opens at the right page, with the source text highlighted.
- When I correct a value, then the new value is saved, the original is kept, and the change is audited.
- While any flagged field is unresolved, I cannot activate the loan.

#### US-04: Activate the loan `[POC]`

As a Loan Operations Analyst, I want to activate the reviewed loan, so that it appears in the portfolio with its schedule and status.

- When every flag is resolved and I activate, then a loan record is created, its contractual schedule is computed (BR-201), and its status becomes `ACTIVE`.
- On activation, ARIAL looks up the loan number in the servicing ledger. If it finds a match, payments are linked. If it does not, the loan shows a "No payment data" warning and only the contractual schedule.
- On activation, the journey stage and alerts are evaluated as of the current as-of date.
- A loan number that already exists cannot be activated a second time.

#### US-05: See the audit history `[POC]`

As an Auditor, I want a time-ordered history of everything that happened to a loan, so that I can evidence control.

- Every agent run, user action, field correction, alert change, stage change, outreach, and default decision appears in time order.
- Each entry shows the actor, time, action, and links to its input and output. Agent entries also show the model and prompt version.
- I can export one loan's history as JSON.

### F2: Loan 360 workspace

#### US-06: Portfolio view `[POC]`

As any user, I want a list of all active loans with their status, so that I can find the ones that need attention.

- Each row shows borrower, loan number, outstanding principal, journey stage, DPD, the number of open alerts, the next due date, and the RM.
- I can filter by journey stage, RM, and "has open alerts", and sort by any column.
- Selecting a row opens that loan's Loan 360.

#### US-07: Loan 360 overview `[POC]`

As any user, I want one screen that summarises a loan, so that I do not have to open documents or other systems.

- The header shows borrower, loan number, journey stage, DPD, RM, and the as-of date.
- Key figures show: original principal, outstanding principal, percent of principal repaid, interest rate, next installment (date, amount, principal and interest split), total past due, days to maturity, payoff estimate, and date of last contact.
- A terms panel shows every extracted term. Each term links to its source.
- Panels for collateral, guarantors, insurance, covenants and reporting requirements, prepayment terms, default rate, and events of default show the extracted values with their sources.
- Every figure matches the expected values in `04-poc-scope-and-demo-data.md` for the seed loans.

#### US-08: Contacts `[POC]`

As an RM or collections specialist, I want every person and address connected to the loan in one list, so that I know who to contact and where formal notices go.

- Contacts include: borrower primary and secondary contacts, authorised signers, guarantors, formal notice addresses for borrower and lender, insurance agent, and the bank RM.
- Each contact shows name, role, organisation, email, phone, address where known, and its source document.
- I can edit a contact or add one. The original extracted value is kept and the change is audited.
- Contacts marked as notice addresses are clearly labelled.

#### US-09: Amortization and payment schedule `[POC]`

As any user, I want the full payment schedule with the principal and interest split of every payment, so that I understand how the loan pays down.

- The schedule lists every installment with: number, due date, payment, interest, principal, interest percent, principal percent, contractual ending balance, and status.
- Status is one of: `PAID`, `PAID_LATE`, `PAST_DUE`, `PARTIALLY_PAID`, `DUE_TODAY`, `UPCOMING`. Paid installments also show the paid date and the days late.
- A chart shows principal and interest for each payment, together with the remaining balance.
- A balloon installment is labelled.
- Totals show total interest over the life of the loan and total payments.
- I can export the schedule as CSV.
- For the seed loans, the schedule matches the fixtures in `fixtures/` to the cent.

#### US-10: Payment history and late payments `[POC]`

As a collections specialist, I want to see every payment received and every late payment, so that I can discuss the account accurately.

- Payment history lists each ledger transaction: date, type, amount, and the installment it was applied to.
- A late-payment summary shows the number of late installments in the last 12 months, late charges assessed, late charges paid, and late charges unpaid (BR-204, BR-206).
- Total past due shows unpaid installment amounts and unpaid late charges separately.

#### US-11: Payoff estimate `[POC]`

As an RM, I want an estimate of what it would take to repay the loan today, so that I can answer a borrower's question quickly.

- The estimate shows its components: outstanding principal, unpaid scheduled interest, interest accrued since the last due date, unpaid late charges, and the total (BR-205).
- It is labelled "Estimate. Confirm with the servicing system before quoting."

#### US-12: Loan brief `[POC]`

As any user, I want a short plain-language summary of the loan, so that I can get up to speed in under a minute.

- The brief has 5 to 8 points covering structure, people, current status, and what needs attention.
- Every point links to its source: a document, a figure, or an alert.
- All amounts and dates in the brief come from the facts payload (Constitution Article 6).
- The brief is regenerated whenever the as-of date or the loan's data changes.

#### US-13: Ask the loan file `[STRETCH]`

As any user, I want to ask a question about the loan in plain language and get a sourced answer.

- Answers cite documents or figures. If no source supports an answer, ARIAL says so.

### F3: Journey stages, alerts, and outreach

#### US-14: Journey stage and timeline `[POC]`

As any user, I want to see where a loan is in its journey and how it got there.

- The current journey stage is derived by BR-301 and shown in the header.
- A timeline shows every stage change with its date, together with key events: funding, first payment, late payments, outreach, and default actions.
- For seed loans, the stage history matches section 6 of `04-poc-scope-and-demo-data.md`.

#### US-15: Alerts and my work queue `[POC]`

As an RM or collections specialist, I want a list of the reach-outs and actions I owe across my loans, so that nothing is missed.

- Alerts are generated by the rules in BR-302 and shown on the Loan 360 and in a work queue filtered by the owner role.
- Each alert shows the rule, the loan, severity, why it fired (with the figures), the recommended action, the due date, and its status.
- Alerts are sorted by severity, then by due date.
- Re-evaluating never creates a duplicate alert (BR-303).

#### US-16: Reach out by email from an alert `[POC]`

As an RM or collections specialist, I want to send a borrower email from an alert with a draft already written, so that I act quickly and accurately.

- When I choose "Reach out" on an alert, then I pick a recipient from the loan's contacts and ARIAL drafts a subject and body appropriate to the alert.
- The draft uses only amounts and dates from the facts payload. Any amount or date in the text that does not match is highlighted, and I cannot send until I fix it or confirm it (BR-305).
- I can edit the draft before sending.
- When I send, then the email goes to the local mail catcher, it is logged on the loan's communications timeline, and the alert becomes `ACTIONED` with a link to the outreach.

#### US-17: Log a call and a promise to pay `[POC]`

As an RM or collections specialist, I want to record a phone call and its outcome, so that the next person knows what was agreed.

- I can log a call against an alert or against the loan, with a contact, an outcome (`REACHED`, `LEFT_VOICEMAIL`, `NO_ANSWER`, `PROMISE_TO_PAY`, `DISPUTE`), and notes.
- A `PROMISE_TO_PAY` outcome requires a promised date and amount.
- If a promised date passes without the promised amount being received, then a broken-promise alert opens (AL-09).

#### US-18: Snooze or dismiss an alert `[POC]`

As an alert owner, I want to snooze or dismiss an alert with a reason.

- Snoozing requires a date and a reason. The alert reappears on that date.
- Dismissing requires a reason.
- `CRITICAL` alerts cannot be dismissed and can be snoozed for at most 7 days (BR-304).

### F4: Default management

#### US-19: Initiate default `[POC]`

As a collections specialist, I want to initiate a default on a seriously delinquent loan, with the evidence assembled for me, so that the decision is quick and well documented.

- "Initiate default" is available only when the loan meets BR-401.
- The form is pre-filled with: DPD, past-due installments with their due dates, amount past due, unpaid late charges, the payment-default cure period from the loan agreement, notice addresses for borrower and guarantors, and the default rate.
- I must enter an internal reason.
- ARIAL generates a draft notice of default from the fixed template (BR-404). I can preview it but not edit it.
- When I submit, then a default case is created with status `PENDING_APPROVAL` and the loan's journey stage becomes `DEFAULT_PENDING_APPROVAL`.
- I can withdraw my own pending case, with a reason.

#### US-20: Approve or reject a default `[POC]`

As a credit officer, I want to review a pending default and approve or reject it, so that no default proceeds without a second person.

- I see the same evidence the initiator saw, the initiator's reason, and the notice preview.
- If I initiated the case, I cannot approve it (BR-402).
- When I approve, then: the case becomes `APPROVED`; the journey stage becomes `IN_DEFAULT`; the notice is finalised as a PDF and stored with the loan's documents; open delinquency alerts close as superseded; and a "Send notice of default" alert opens for collections (AL-10).
- When I reject, I must give a reason. The case becomes `REJECTED` and the journey stage returns to the stage BR-301 derives.
- A collections specialist can mark the notice as sent, with the method and the date. This closes AL-10.

### Later stories `[LATER]`

- Waive a late charge with maker-checker.
- Cure and reinstate a defaulted loan.
- Non-payment events of default, such as an insurance lapse or a covenant breach.
- Track receipt of financial statements and compliance certificates (planned as AL-11).
- Send physical letters.
- Write actions back to the servicing system.
- Single sign-on.

## 9. Functional requirements

### 9.1 F1: Intake and activation

| ID | Requirement | Priority |
|---|---|---|
| FR-101 | MUST accept 1 to 20 PDF files of up to 25 MB each per intake | POC |
| FR-102 | MUST store each file with its SHA-256 hash and reject an exact duplicate within the same intake | POC |
| FR-103 | MUST classify each document into one type from section 10.1, with a confidence score | POC |
| FR-104 | MUST produce a completeness report against BR-101 and stop at `INCOMPLETE` when anything is missing | POC |
| FR-105 | MUST extract the fields in section 10.2, each with value, confidence, document, page, and source text | POC |
| FR-106 | MUST run the consistency checks in BR-103 and the support checks in BR-104 | POC |
| FR-107 | MUST list flagged fields first and show the source page beside the field | POC |
| FR-108 | MUST keep the original extracted value when a person corrects it | POC |
| FR-109 | MUST block activation while any flag is unresolved | POC |
| FR-110 | MUST compute the contractual schedule on activation and link servicing ledger data by loan number | POC |
| FR-111 | MUST reject activation if the loan number already exists | POC |
| FR-112 | SHOULD accept scanned or image-only PDFs | LATER |
| FR-113 | MUST list packages waiting for intake and start an intake from a chosen package, as in US-21 | POC |
| FR-114 | MUST let a user add a package's late-arriving files to its open intake | POC |

### 9.2 F2: Loan 360

| ID | Requirement | Priority |
|---|---|---|
| FR-201 | MUST provide a portfolio list with the columns, filters, and sorting in US-06 | POC |
| FR-202 | MUST provide a Loan 360 screen with the header, key figures, and panels in US-07 | POC |
| FR-203 | MUST link every displayed term to its source document and page | POC |
| FR-204 | MUST provide a contacts list with editing and audit, as in US-08 | POC |
| FR-205 | MUST compute and display the schedule using BR-201, with installment status from BR-203 | POC |
| FR-206 | MUST show a chart of principal and interest per payment, with the remaining balance | POC |
| FR-207 | MUST export the schedule as CSV | POC |
| FR-208 | MUST show payment history and the late-payment summary from BR-204 and BR-206 | POC |
| FR-209 | MUST compute the payoff estimate by BR-205 and label it as an estimate | POC |
| FR-210 | MUST generate the loan brief from a facts payload, with sources on every point | POC |
| FR-211 | MUST show a "No payment data" warning when no ledger match exists | POC |
| FR-212 | MUST show the as-of date on every screen that displays a computed figure | POC |
| FR-213 | SHOULD answer questions about the loan file with citations | STRETCH |
| FR-214 | SHOULD export a one-page loan summary as a PDF | STRETCH |

### 9.3 F3: Stages, alerts, outreach

| ID | Requirement | Priority |
|---|---|---|
| FR-301 | MUST derive the journey stage by BR-301 and keep stage history | POC |
| FR-302 | MUST derive stage history for a newly activated loan by replaying event dates (BR-301) | POC |
| FR-303 | MUST evaluate the alert rules in BR-302 on activation, on every ledger refresh, on any change to the as-of date, and on request | POC |
| FR-304 | MUST de-duplicate and supersede alerts by BR-303 | POC |
| FR-305 | MUST provide a work queue per owner role | POC |
| FR-306 | MUST draft outreach emails from a facts payload and block sending on unmatched figures (BR-305) | POC |
| FR-307 | MUST send email only through the mail port to the local mail catcher | POC |
| FR-308 | MUST log every sent email and logged call on the loan's communications timeline | POC |
| FR-309 | MUST support call logging with outcomes and promises to pay | POC |
| FR-310 | MUST support snooze and dismiss with the limits in BR-304 | POC |
| FR-311 | MUST restrict email recipients to contacts on the loan record | POC |

### 9.4 F4: Default management

| ID | Requirement | Priority |
|---|---|---|
| FR-401 | MUST allow default initiation only when BR-401 holds | POC |
| FR-402 | MUST pre-fill the default form with the evidence in US-19 | POC |
| FR-403 | MUST generate the notice of default from the fixed template in BR-404 | POC |
| FR-404 | MUST enforce maker-checker by BR-402 | POC |
| FR-405 | MUST apply the state changes in US-20 on approval and on rejection | POC |
| FR-406 | MUST store the final notice as a PDF in the loan's documents | POC |
| FR-407 | MUST let collections mark the notice as sent, with the method and the date | POC |
| FR-408 | MUST make every default-case transition idempotent | POC |

### 9.5 Cross-cutting

| ID | Requirement | Priority |
|---|---|---|
| FR-901 | MUST write an append-only audit event for every action listed in US-05 | POC |
| FR-902 | MUST provide an audit timeline per loan and a JSON export | POC |
| FR-903 | MUST enforce the permissions in section 11 in the API | POC |
| FR-904 | MUST take the as-of date from the clock port. In demo mode, a control in the header changes it | POC |
| FR-905 | MUST provide a demo user switcher in demo mode only | POC |

## 10. Data requirements

### 10.1 Document types

| Code | Document | Required |
|---|---|---|
| `PROMISSORY_NOTE` | Promissory note | Yes |
| `LOAN_AGREEMENT` | Loan agreement | Yes |
| `LOAN_APPLICATION` | Loan application | Yes |
| `GUARANTY` | Guaranty agreement | Yes, one per guarantor named in the loan agreement |
| `SECURITY_AGREEMENT` | Security agreement | No |
| `INSURANCE_CERTIFICATE` | Certificate of insurance | No |
| `CLOSING_STATEMENT` | Closing or disbursement statement | No |
| `OTHER` | Anything else | No |

### 10.2 Extracted fields

| Document | Fields |
|---|---|
| `PROMISSORY_NOTE` | Loan number; borrower legal names; lender name; principal amount; note date; rate type; annual interest rate; day-count basis; payment frequency; stated installment amount; first payment date; payment day of month; number of installments; amortization period in months; maturity date; balloon (yes or no); late charge percent; grace period in days; default rate increment; prepayment terms (text); signatories (name, title) |
| `LOAN_AGREEMENT` | Agreement date; parties; loan amount; guarantors named; collateral summary; financial covenants (list of text); reporting requirements (type, frequency, due days); insurance requirements (text); events of default (list of text); payment-default cure period in days; notice address for borrower (attention, address, email); notice address for lender; governing law |
| `LOAN_APPLICATION` | Borrower legal name; trade name; tax ID (synthetic); entity type; industry code; business address; primary contact (name, title, email, phone); secondary contact; relationship manager name |
| `GUARANTY` | Guarantor name; guarantor type (individual or entity); limited or unlimited; limit amount; guarantor address, email, phone; guaranty date |
| `SECURITY_AGREEMENT` | Collateral description; UCC filing jurisdiction; filing number |
| `INSURANCE_CERTIFICATE` | Insured name; carrier; policy number; coverage type; effective date; expiry date; lender named as loss payee (yes or no); agent name, email, phone |
| `CLOSING_STATEMENT` | Funding date; amount disbursed; closing fees |

### 10.3 Servicing ledger data

ARIAL reads, and never writes, these records for each loan number.

| Field | Meaning |
|---|---|
| `transaction_id` | Unique ID |
| `loan_number` | Matches the loan number on the note |
| `effective_date` | Date the funds were received |
| `type` | `INSTALLMENT_PAYMENT` or `LATE_CHARGE_PAYMENT` |
| `amount` | Decimal amount |
| `installment_number` | The installment the payment is applied to |

### 10.4 Intake queue package

| Field | Meaning |
|---|---|
| `key` | Package identifier |
| `borrower`, `loan_number`, `principal` | Shown in the queue, taken from the package's documents |
| `files` | The PDFs available when the package arrives |
| `held_back_files` | Files that arrive later and are added to the open intake (FR-114) |
| `received`, `source`, `note` | When and from whom the package arrived, and an optional note |

In the POC the queue is read from the seed files in `fixtures/seed/loans/` whose `queue` entry is set. In production it would be a document drop folder or the closing system `[LATER]`.

### 10.5 Loan record

The activated loan record holds the confirmed extracted fields, the contacts, references to the source documents, the servicing ledger link, and computed state. Computed state (schedule, delinquency, payoff, stage, alerts) is always recomputed from inputs and the as-of date. It is stored only as a cache and for history.

## 11. Roles and permissions

| Action | Ops Analyst | RM | Collections | Credit Officer | Auditor |
|---|---|---|---|---|---|
| Start an intake from the queue, upload documents, resolve flags, activate | Yes | | | | |
| View portfolio and Loan 360 | Yes | Yes | Yes | Yes | Yes |
| Edit or add contacts | Yes | Yes | Yes | | |
| Send email or log a call | | Yes | Yes | | |
| Snooze or dismiss an alert | | Own alerts | Own alerts | | |
| Initiate or withdraw a default | | | Yes | | |
| Approve or reject a default | | | | Yes | |
| Mark a notice of default as sent | | | Yes | | |
| View and export the audit timeline | | | | Yes | Yes |
| Change the as-of date (demo mode only) | Yes | Yes | Yes | Yes | Yes |

"Own alerts" means alerts whose owner role matches the user's role.

## 12. Business rules

### 12.1 Intake

| ID | Rule |
|---|---|
| BR-101 | A package is complete when it contains at least one `PROMISSORY_NOTE`, one `LOAN_AGREEMENT`, one `LOAN_APPLICATION`, and one `GUARANTY` for each guarantor the loan agreement names. Completeness is checked again after extraction, once the guarantors are known |
| BR-102 | Thresholds: a document classification below 0.80 is flagged; an extracted field below 0.90 is flagged |
| BR-103 | Consistency checks. Each failure flags the fields involved: (a) the borrower legal name matches across all documents, ignoring case, punctuation, and the suffixes Inc, LLC, Co, Corp, and Company; (b) the principal on the note equals the loan amount in the agreement; (c) the stated installment on the note is within 1.00 of the payment BR-201 computes; (d) the maturity date on the note equals the due date of the final installment BR-201 computes; (e) every guarantor named in the agreement has a matching guaranty; (f) the insured name on the insurance certificate matches the borrower; (g) the tax ID matches wherever it appears |
| BR-104 | Supported terms in the POC: fixed rate, 30/360 day count, monthly payments, level principal and interest payments, an optional balloon. Any other value is flagged as unsupported, and the loan cannot be activated |

### 12.2 Financial calculations

All amounts use exact decimals. "Round" means round half up to 0.01.

| ID | Rule |
|---|---|
| BR-201 | **Contractual schedule.** Monthly rate r = annual rate ÷ 12. Level payment PMT = round(P × r ÷ (1 − (1 + r)^−A)), where P is principal and A is the amortization period in months. For installment k from 1 to N (number of installments): due date = first payment date plus (k − 1) months; interest = round(opening balance × r); principal = PMT − interest; ending balance = opening balance − principal. The final installment N repays the whole opening balance: principal = opening balance, and payment = interest + opening balance. When N < A, this final installment is the balloon. Interest percent = interest ÷ payment × 100 and principal percent = principal ÷ payment × 100, both rounded to 2 decimals |
| BR-202 | **Payment application.** Ledger transactions with an effective date after D are ignored. Each `INSTALLMENT_PAYMENT` is applied to its stated installment: first to that installment's interest, then to its principal. An installment is fully paid once the payments applied to it equal its scheduled payment. Its paid date is the date of the payment that completed it. Each `LATE_CHARGE_PAYMENT` is applied to the late charge of its stated installment. Overpayments are flagged as a data issue and are not applied to other installments |
| BR-203 | **Installment status** as of date D: `PAID` if fully paid with paid date ≤ due date + grace days; `PAID_LATE` if fully paid with paid date > due date + grace days; `PAST_DUE` if not fully paid, nothing applied, and D > due date; `PARTIALLY_PAID` if something but not all has been applied and D > due date; `DUE_TODAY` if D = due date and not fully paid; `UPCOMING` if D < due date. Days late = paid date − due date |
| BR-204 | **Delinquency.** An installment is past due when D > its due date and it is not fully paid. DPD = D − the due date of the oldest past-due installment, or 0 if none is past due. Bucket: `CURRENT` (0), `1-29`, `30-59`, `60-89`, `90+`. Amount past due = the sum of (scheduled payment − amount applied) over past-due installments |
| BR-205 | **Payoff estimate.** Outstanding principal = original principal − all principal applied. Unpaid scheduled interest = the sum of (scheduled interest − interest applied) over installments with due date ≤ D. Per diem = round(outstanding principal × annual rate ÷ 360). Accrued since last due = per diem × (D − the most recent due date ≤ D). Payoff estimate = outstanding principal + unpaid scheduled interest + accrued since last due + unpaid late charges |
| BR-206 | **Late charges.** A late charge is assessed once for an installment that is not fully paid by its due date + grace days, as of D. Amount = round(late charge percent × scheduled payment). No late charge applies to the final balloon installment. Late installments in the last 12 months = installments with a due date in (D − 365, D] that have a late charge assessed |
| BR-207 | **Days to maturity** = maturity date − D |
| BR-208 | **Default rate** = annual rate + default rate increment. In the POC it is displayed only and does not change any calculation |

### 12.3 Journey stages

| ID | Rule |
|---|---|
| BR-301 | The journey stage as of D is the first matching row below, checked from top to bottom |

| Order | Stage | Condition |
|---|---|---|
| 1 | `PAID_OFF` | Outstanding principal is 0 |
| 2 | `IN_DEFAULT` | The loan has an approved default case |
| 3 | `DEFAULT_PENDING_APPROVAL` | The loan has a pending default case |
| 4 | `DEFAULT_REVIEW` | DPD ≥ 90 |
| 5 | `DELINQUENT` | DPD between 30 and 89 |
| 6 | `EARLY_DELINQUENCY` | DPD between 1 and 29 |
| 7 | `MATURING` | Days to maturity ≤ 90 |
| 8 | `ONBOARDING` | No installment has a due date ≤ D |
| 9 | `PERFORMING` | Anything else |

Stage history is produced by evaluating the stage on every event date from the funding date to D. Event dates are: the funding date; every due date; every due date + 1; every due date + 30; every due date + 90; every ledger transaction date; maturity date − 90; and every default-case transition date. Consecutive identical stages are merged.

### 12.4 Alerts

| ID | Rule |
|---|---|
| BR-302 | Alerts are generated by the rules in the table below |
| BR-303 | Each alert has a unique key made of rule ID, loan ID, and an anchor (the installment number, maturity date, insurance expiry date, promise ID, or default case ID). Re-evaluating never creates a second alert with the same key. When a delinquency alert opens for an anchor installment (AL-03 to AL-06), any lower delinquency alert open for the same loan closes with status `SUPERSEDED`. When every installment is paid, open delinquency alerts close with status `RESOLVED`. Alerts are evaluated only as of D. They are not replayed for past dates, unlike stage history |
| BR-304 | Alert statuses: `OPEN`, `SNOOZED`, `ACTIONED`, `DISMISSED`, `SUPERSEDED`, `RESOLVED`. `CRITICAL` alerts cannot be dismissed and can be snoozed for at most 7 days |
| BR-305 | **Outreach fact check.** Every currency amount and every date in an outreach draft, after normalising formats, MUST equal a value in the draft's facts payload. Unmatched values are highlighted. Send is blocked until each one is edited out or explicitly confirmed by the user, and each confirmation is audited |
| BR-306 | Recipients must be contacts on the loan. Demo emails go only to `.example` addresses through the local mail catcher |

| Rule | Name | Fires when (as of D) | Severity | Owner | Recommended action | Due |
|---|---|---|---|---|---|---|
| AL-01 | Welcome | Loan activated and funding date within the last 30 days | INFO | rm | Welcome email or call | Activation + 5 days |
| AL-02 | First payment reminder | First due date within the next 10 days and not paid | INFO | rm | Reminder email | First due date − 3 days |
| AL-03 | Past grace | DPD > grace days and DPD < 30 | WARNING | rm | Courtesy call and late-notice email | D |
| AL-04 | 30 days past due | DPD 30 to 59 | HIGH | collections | Formal delinquency email and call | D |
| AL-05 | 60 days past due | DPD 60 to 89 | HIGH | collections | Demand email; prepare for default review | D |
| AL-06 | Default review | DPD ≥ 90 and no approved default case. Stays open while a case is pending | CRITICAL | collections | Review for default; "Initiate default" is enabled when BR-401 holds | D |
| AL-07 | Maturity approaching | Days to maturity ≤ 90 and stage is not `IN_DEFAULT` | WARNING | rm | Renewal or payoff conversation. Show the balloon amount if one applies | Maturity − 60 days |
| AL-08 | Insurance expiring | Insurance expiry within the next 30 days, or already passed | WARNING | rm | Request a renewed certificate from the borrower or agent | Expiry date |
| AL-09 | Broken promise | A promised date has passed and less than the promised amount was received after the promise was made | HIGH | collections | Follow-up call | D |
| AL-10 | Send notice of default | Default case approved and notice not yet marked as sent | HIGH | collections | Send the notice and mark it as sent | Approval + 2 days |

### 12.5 Default management

| ID | Rule |
|---|---|
| BR-401 | Default initiation is allowed when the journey stage is `DEFAULT_REVIEW` and no pending or approved default case exists. In the POC only payment defaults are supported |
| BR-402 | The approver must hold the `credit_officer` role and must not be the initiator |
| BR-403 | Default case statuses: `PENDING_APPROVAL`, `APPROVED`, `REJECTED`, `WITHDRAWN`. Only `PENDING_APPROVAL` can change. Approval and rejection each record the user, the time, and the reason |
| BR-404 | The notice of default template includes: the notice date (the approval date); the borrower's name and notice address; copies to each guarantor at their address; the lender's name; the loan number, note date, and original principal; a list of the past-due installments with due dates and amounts; unpaid late charges; total amount past due as of the notice date; the cure period in days from the loan agreement; the default rate; a reservation-of-rights statement; and a signature block naming the approving credit officer. Every page carries the footer "SYNTHETIC TEMPLATE. NOT LEGAL ADVICE. FOR DEMONSTRATION ONLY" |
| BR-405 | On approval, open alerts AL-03 to AL-06 and AL-09 close with status `SUPERSEDED`, and AL-10 opens |

## 13. Non-functional requirements

| ID | Category | Requirement | Priority |
|---|---|---|---|
| NFR-01 | Performance | Classification and extraction of an 8-document package finish within 3 minutes | POC |
| NFR-02 | Performance | Loan 360 and portfolio load within 2 seconds for up to 500 loans | POC |
| NFR-03 | Correctness | Domain calculations match the expected values and fixtures to the cent | POC |
| NFR-04 | Determinism | The same inputs and as-of date always produce the same outputs | POC |
| NFR-05 | Auditability | A loan's full history can be reconstructed from the audit log alone | POC |
| NFR-06 | Security | Synthetic data only. Secrets kept outside the repository. Permissions enforced in the API | POC |
| NFR-07 | Accessibility | The web app meets WCAG 2.1 AA for contrast, keyboard use, and labels | POC |
| NFR-08 | Reliability | A failed agent step can be retried without restarting the intake | POC |
| NFR-09 | Operability | The demo starts from a clean checkout with `make demo` | POC |
| NFR-10 | Maintainability | Domain code has no framework dependencies. Type checking is strict | POC |
| NFR-11 | Security | Customer-managed encryption, private networking, and SSO | LATER |
| NFR-12 | Compliance | Model risk validation and registration in the model inventory | LATER |

## 14. Assumptions

1. Loans are fixed-rate, amortizing commercial term loans, possibly with a balloon, and pay monthly on the 1st.
2. Each loan has one borrower and one note.
3. All documents are text-based English PDFs.
4. USD only.
5. Origination documents do not contain payment history, so it comes from the servicing ledger (mocked).
6. KYC, sanctions, and credit decisions happen outside ARIAL.
7. The late charge, grace period, cure period, and default rate figures in the seed documents are invented.
8. The notice of default template is illustrative, not legal language.

## 15. Open questions

- `[NEEDS CLARIFICATION]` Whether the $405MM claim applies to this narrower scope.
- `[NEEDS CLARIFICATION]` In production, the source of payment history: Loan IQ, a core banking system, or a data warehouse.
- `[NEEDS CLARIFICATION]` The client's actual delinquency escalation ladder and who owns each step.
- `[NEEDS CLARIFICATION]` Whether default initiation in production also triggers anything in the servicing system, such as a non-accrual flag.
- `[NEEDS CLARIFICATION]` Which outreach channels are approved for production (email, letter, portal).
- `[NEEDS CLARIFICATION]` Who owns the repository and code after handoff, under the SOW.
