# ARIAL POC Scope and Demo Data

This file defines what the proof of concept builds, the synthetic data it runs on, the expected results, and what "done" means. Requirement IDs refer to `02-requirements.md`, and components refer to `03-architecture.md`.

All borrowers, people, addresses, and figures are fictional. Every email address uses the reserved `.example` domain.

---

## 1. Objective

In a live demo of about 12 minutes, show that:

1. A commercial loan's origination PDFs become a reviewed, sourced loan record.
2. Every role gets one place to see a loan's terms, contacts, schedule with the principal and interest split, payments, late payments, payoff, and journey stage.
3. ARIAL tells each role which reach-outs are due, and the user can act from the same place.
4. A default on a seriously delinquent loan is initiated and approved by two different people, with a generated notice and a full audit trail.

## 2. Scope

### In scope

- Every story and requirement tagged `[POC]`, across features F1 to F4.
- Agents AG-01 to AG-04.
- The domain core with every BR-2xx, BR-3xx, and BR-4xx rule.
- Three synthetic loans with generated PDF packages and mock ledger data.
- Mailpit as the local mail catcher.
- A one-command start, CI, and the end-to-end demo test.

### Out of scope

- Everything tagged `[LATER]`.
- `[STRETCH]` items until the definition of done in section 10 is met.
- Real servicing system integration, real email delivery, and real authentication.
- Variable rates, revolvers, partial-month interest, prepayments, and payment reversals.

## 3. Demo configuration

| Setting | Value |
|---|---|
| `ARIAL_DEMO_MODE` | `1` |
| `ARIAL_AS_OF_DATE` | `2026-12-15` |
| `ARIAL_LENDER_NAME` | `Demo Commercial Bank, N.A.` (change this for the client if wanted) |
| Lender notice address | Attn: Commercial Loan Servicing, 1 Demo Plaza, Phoenix, AZ 85004, servicing@demobank.example |
| `ARIAL_LLM_MODE` | `recorded` for the scripted demo, `live` for rehearsal |
| Mailpit UI | `http://localhost:8025` |

## 4. Seed users

| User ID | Name | Role |
|---|---|---|
| `u-ops-01` | Marcus Oyelaran | `ops_analyst` |
| `u-rm-01` | Dana Whitfield | `rm` |
| `u-col-01` | Tomas Herrera | `collections` |
| `u-co-01` | Priya Raman | `credit_officer` |
| `u-aud-01` | Samuel Achterberg | `auditor` |

Dana Whitfield is the RM on all three loans.

## 5. Seed loans at a glance

| Key | Borrower | Loan no. | Story it tells | How it gets into the demo |
|---|---|---|---|---|
| A | Copperline Fabrication, Inc. | 4100-0231 | Healthy loan with an insurance renewal due | Pre-loaded by `make seed` |
| B | Saguaro Ridge Logistics LLC | 4100-0388 | 105 days past due, ready for default | Pre-loaded by `make seed` |
| C | Verde Canyon Foods Co. | 4100-0117 | Live intake. Early delinquency and a balloon maturing in 76 days | Uploaded live during the demo |

`make seed` runs the real intake pipeline on the A and B packages, using recorded agent outputs, and resolves their flags as user `seed`. Every one of those steps is audited.

---

## 6. Loan details and expected results

All expected values are as of **2026-12-15** and are exact to the cent. Full schedules are in `fixtures/expected_schedule_loan_{A,B,C}.csv`.

### 6.1 Loan A: Copperline Fabrication, Inc.

**Borrower:** Arizona corporation. Tax ID 00-1234567 (synthetic). NAICS 332312. 4100 Foundry Row, Mesa, AZ 85210.

**Package (6 PDFs):** `PROMISSORY_NOTE`, `LOAN_AGREEMENT`, `LOAN_APPLICATION`, `SECURITY_AGREEMENT`, `INSURANCE_CERTIFICATE`, `CLOSING_STATEMENT`.

| Term | Value |
|---|---|
| Note date and funding date | 2025-01-15 |
| Principal | 6,000,000.00 |
| Rate | 7.25% fixed, 30/360 |
| First payment | 2025-03-01, then monthly on the 1st |
| Installments and amortization | 60 and 60 months. Fully amortizing |
| Stated installment | 119,516.17 |
| Maturity | 2030-02-01 |
| Late charge | 5% of the installment after 10 days |
| Default rate increment | +4.00% |
| Payment-default cure period | 10 days |
| Prepayment | 2% of the amount prepaid in years 1 and 2, 1% in year 3, none after that |
| Collateral | All equipment, plus a blanket lien on business assets. UCC filing AZ 2025-0012345 |
| Guarantors | None |
| Covenants | Minimum DSCR of 1.25x, tested annually |
| Reporting | Audited annual statements within 120 days of fiscal year end. Quarterly compliance certificate within 45 days |
| Insurance | Desert Mutual Insurance Co., policy CP-778812, property and equipment, 2026-01-10 to 2027-01-10, lender named as loss payee |

**Contacts**

| Role | Name | Details |
|---|---|---|
| Borrower primary | Elena Vasquez, CFO | elena.vasquez@copperline.example, (480) 555-0123 |
| Borrower secondary, signer | Mark Delgado, CEO | mark.delgado@copperline.example, (480) 555-0124 |
| Borrower notice | Attn: Chief Financial Officer | 4100 Foundry Row, Mesa, AZ 85210, notices@copperline.example |
| Insurance agent | Kyle Brandt, Desert Mutual Agency | kbrandt@desertmutual.example, (480) 555-0187 |
| Bank RM | Dana Whitfield | dana.whitfield@demobank.example |

**Ledger:** one `INSTALLMENT_PAYMENT` of 119,516.17 on each due date from 2025-03-01 through 2027-06-01. Payments dated after the as-of date are ignored (BR-202), so time travel in the demo keeps working.

**Expected results**

| Figure | Value |
|---|---|
| Installments due by as-of | 22 |
| DPD, bucket | 0, `CURRENT` |
| Outstanding principal | 4,047,117.99 |
| Principal repaid | 1,952,882.01 (32.55%) |
| Interest paid to date | 676,473.73 |
| Installment 1 (2025-03-01) | 119,516.17 = interest 36,250.00 (30.33%) + principal 83,266.17 (69.67%) |
| Next installment, #23 (2027-01-01) | 119,516.17 = interest 24,451.34 (20.46%) + principal 95,064.83 (79.54%) |
| Final installment, #60 (2030-02-01) | 119,516.04 = interest 717.74 + principal 118,798.30 |
| Total interest over the loan's life | 1,170,970.07 |
| Total payments | 7,170,970.07 |
| Late charges | None |
| Per diem, and accrued for 14 days | 815.04, and 11,410.56 |
| Payoff estimate | 4,058,528.55 |
| Days to maturity | 1,144 |
| Journey stage | `PERFORMING` |

**Stage history:** 2025-01-15 `ONBOARDING`, then 2025-03-01 `PERFORMING` to the present.

**Open alerts:** AL-08 Insurance expiring (expiry 2027-01-10, 26 days away). WARNING, owner `rm`, due 2027-01-10.

### 6.2 Loan B: Saguaro Ridge Logistics LLC

**Borrower:** Arizona limited liability company. Tax ID 00-7654321 (synthetic). NAICS 484121. 2250 Freightway Dr, Phoenix, AZ 85043.

**Package (6 PDFs):** `PROMISSORY_NOTE`, `LOAN_AGREEMENT`, `LOAN_APPLICATION`, `GUARANTY`, `SECURITY_AGREEMENT`, `INSURANCE_CERTIFICATE`.

| Term | Value |
|---|---|
| Note date and funding date | 2025-06-02 |
| Principal | 2,400,000.00 |
| Rate | 8.10% fixed, 30/360 |
| First payment | 2025-07-01, then monthly on the 1st |
| Installments and amortization | 84 and 84 months. Fully amortizing |
| Stated installment | 37,526.60 |
| Maturity | 2032-06-01 |
| Late charge | 5% of the installment after 10 days |
| Default rate increment | +5.00% |
| Payment-default cure period | 10 days |
| Prepayment | No penalty |
| Collateral | Tractor and trailer fleet, with titles noted. UCC filing AZ 2025-0047710 |
| Guarantor | Rafael Montoya, individual, unlimited |
| Insurance | Copper State Insurance Group, policy AL-554120, auto liability and physical damage, 2026-04-01 to 2027-04-01 |

**Contacts**

| Role | Name | Details |
|---|---|---|
| Borrower primary, signer | Rafael Montoya, Managing Member | rafael.montoya@saguaroridge.example, (602) 555-0142 |
| Borrower secondary | Jenna Pike, Controller | jenna.pike@saguaroridge.example, (602) 555-0143 |
| Borrower notice | Attn: Managing Member | 2250 Freightway Dr, Phoenix, AZ 85043, notices@saguaroridge.example |
| Guarantor | Rafael Montoya | 77 Ironwood Ln, Phoenix, AZ 85018, rafael.montoya@saguaroridge.example |
| Insurance agent | Lori Chen, Copper State Insurance Group | lchen@copperstate.example, (602) 555-0190 |
| Bank RM | Dana Whitfield | dana.whitfield@demobank.example |

**Ledger:** installments 1 to 12 each paid on the due date. Installment 13 paid 2026-07-18. Installment 14 paid 2026-08-29. No late-charge payments. Nothing after that.

**Expected results**

| Figure | Value |
|---|---|
| Installments due by as-of | 18 |
| Past-due installments | #15 (2026-09-01), #16 (2026-10-01), #17 (2026-11-01), #18 (2026-12-01) |
| DPD, bucket | 105, `90+` |
| Past-due installment amount | 150,106.40 |
| Late charges assessed | 6 × 1,876.33 = 11,257.98 (installments 13 to 18). Paid 0.00. Unpaid 11,257.98 |
| Total past due | 161,364.38 |
| Late installments in last 12 months | 6 |
| Outstanding principal | 2,087,967.39 |
| Principal repaid | 312,032.61 (13.00%) |
| Contractual balance after #18 | 1,993,282.81 |
| Unpaid scheduled interest | 55,421.82 |
| Per diem, and accrued for 14 days | 469.79, and 6,577.06 |
| Payoff estimate | 2,161,224.25 |
| Installment 1 (2025-07-01) | 37,526.60 = interest 16,200.00 (43.17%) + principal 21,326.60 (56.83%) |
| Next installment, #19 (2027-01-01) | 37,526.60 = interest 13,454.66 (35.85%) + principal 24,071.94 (64.15%) |
| Final installment, #84 (2032-06-01) | 37,526.39 |
| Total interest over the loan's life | 752,234.19 |
| Total payments | 3,152,234.19 |
| Default rate | 13.10% |
| Days to maturity | 1,995 |
| Journey stage | `DEFAULT_REVIEW` |

**Stage history**

| From | Stage |
|---|---|
| 2025-06-02 | `ONBOARDING` |
| 2025-07-01 | `PERFORMING` |
| 2026-07-02 | `EARLY_DELINQUENCY` |
| 2026-07-18 | `PERFORMING` |
| 2026-08-02 | `EARLY_DELINQUENCY` |
| 2026-08-29 | `PERFORMING` |
| 2026-09-02 | `EARLY_DELINQUENCY` |
| 2026-10-01 | `DELINQUENT` |
| 2026-11-30 | `DEFAULT_REVIEW` |

**Open alerts:** AL-06 Default review, anchored to installment 15. CRITICAL, owner `collections`.

**Seeded activity history** (loaded by `make seed`, attributed to the seeded users, and audited as seed data):

| Date | Channel | By | Contact | Summary |
|---|---|---|---|---|
| 2026-09-14 | Email | Dana Whitfield | Rafael Montoya | Late notice for the 2026-09-01 installment |
| 2026-10-02 | Call | Tomas Herrera | Rafael Montoya | `NO_ANSWER` |
| 2026-10-05 | Call | Tomas Herrera | Rafael Montoya | `REACHED`. Borrower says the loss of a major contract has made cash tight |
| 2026-11-04 | Email | Tomas Herrera | Rafael Montoya, copy to Jenna Pike | Demand for payment of three past-due installments |

**After default approval in the demo** (approval date 2026-12-15):

- The notice lists installments 15 to 18, late charges of 11,257.98, a total past due of 161,364.38, a cure period of 10 days, and a default rate of 13.10%. It is addressed to the borrower notice address, with a copy to the guarantor.
- The journey stage becomes `IN_DEFAULT`. AL-06 becomes `SUPERSEDED`. AL-10 opens with a due date of 2026-12-17.

### 6.3 Loan C: Verde Canyon Foods Co.

**Borrower:** Arizona corporation. Tax ID 00-2468135 (synthetic). NAICS 311991. 910 Mesquite Way, Tempe, AZ 85281.

**Package (7 PDFs):** `PROMISSORY_NOTE`, `LOAN_AGREEMENT`, `LOAN_APPLICATION`, `GUARANTY`, `SECURITY_AGREEMENT`, `INSURANCE_CERTIFICATE`, `CLOSING_STATEMENT`.

| Term | Value |
|---|---|
| Note date and funding date | 2022-02-15 |
| Principal | 1,250,000.00 |
| Rate | 6.50% fixed, 30/360 |
| First payment | 2022-04-01, then monthly on the 1st |
| Installments and amortization | 60 installments over a 240-month amortization. Balloon at maturity |
| Stated installment | 9,319.66 |
| Maturity | 2027-03-01 |
| Late charge | 5% of the installment after 10 days. No late charge applies to the balloon |
| Default rate increment | +4.00% |
| Payment-default cure period | 15 days |
| Prepayment | No penalty |
| Collateral | Inventory, receivables, and production equipment. UCC filing AZ 2022-0008821 |
| Guarantor | Okafor Family Holdings LLC, entity, limited to 500,000.00 |
| Insurance | Grand Mesa Insurance Co., policy PF-30219, property and product liability, 2026-07-01 to 2027-07-01 |

**Contacts**

| Role | Name | Details |
|---|---|---|
| Borrower primary, signer | Hannah Okafor, President | hannah.okafor@verdecanyon.example, (480) 555-0161 |
| Borrower secondary | Luis Ortega, Controller | luis.ortega@verdecanyon.example, (480) 555-0162 |
| Borrower notice | Attn: President | 910 Mesquite Way, Tempe, AZ 85281, notices@verdecanyon.example |
| Guarantor | Okafor Family Holdings LLC | 15 Palo Verde Ct, Scottsdale, AZ 85251, holdings@okaforfamily.example |
| Insurance agent | Nora Feld, Grand Mesa Insurance Co. | nfeld@grandmesa.example, (480) 555-0175 |
| Bank RM | Dana Whitfield | dana.whitfield@demobank.example |

**Planted review items for the live intake**

1. The insurance certificate names the insured as "Verde Canyon **Food Company**", which fails BR-103(f).
2. The grace period in the note appears only in a small-print clause. In demo mode, its confidence is forced to 0.84 so that it is flagged under BR-102. The correct value is 10 days.
3. The scripted demo first uploads the package without the guaranty. Once the loan agreement is extracted and the guarantor identified, the intake goes to `INCOMPLETE` under BR-101.

**Ledger:** installments 1 to 56 each paid on the due date, except installment 50 (due 2026-05-01), which was paid on 2026-05-16, together with a `LATE_CHARGE_PAYMENT` of 465.98 on the same day. Installment 57 is unpaid. Nothing after that.

**Expected results**

| Figure | Value |
|---|---|
| Installments due by as-of | 57 |
| Past-due installments | #57 (2026-12-01) |
| DPD, bucket | 14, `1-29` |
| Past-due installment amount | 9,319.66 |
| Late charges assessed | 2 × 465.98 = 931.96 (installments 50 and 57). Paid 465.98. Unpaid 465.98 |
| Total past due | 9,785.64 |
| Late installments in last 12 months | 2 |
| Outstanding principal | 1,083,773.69 |
| Principal repaid | 166,226.31 (13.30%) |
| Contractual balance after #57 | 1,080,324.47 |
| Unpaid scheduled interest | 5,870.44 |
| Per diem, and accrued for 14 days | 195.68, and 2,739.52 |
| Payoff estimate | 1,092,849.63 |
| Installment 1 (2022-04-01) | 9,319.66 = interest 6,770.83 (72.65%) + principal 2,548.83 (27.35%) |
| Next installment, #58 (2027-01-01) | 9,319.66 = interest 5,851.76 (62.79%) + principal 3,467.90 (37.21%) |
| Balloon, #60 (2027-03-01) | 1,079,183.97 = interest 5,814.09 + principal 1,073,369.88 |
| Total interest over the loan's life | 379,043.91 |
| Total payments | 1,629,043.91 |
| Days to maturity | 76 |
| Journey stage | `EARLY_DELINQUENCY` |

**Stage history**

| From | Stage |
|---|---|
| 2022-02-15 | `ONBOARDING` |
| 2022-04-01 | `PERFORMING` |
| 2026-05-02 | `EARLY_DELINQUENCY` |
| 2026-05-16 | `PERFORMING` |
| 2026-12-01 | `MATURING` |
| 2026-12-02 | `EARLY_DELINQUENCY` |

**Open alerts**

| Rule | Anchor | Severity | Owner | Due |
|---|---|---|---|---|
| AL-03 Past grace | Installment 57 | WARNING | rm | 2026-12-15 |
| AL-07 Maturity approaching (shows the balloon of 1,079,183.97) | Maturity 2027-03-01 | WARNING | rm | 2026-12-31 |

### 6.4 Time-travel check (optional demo step)

If the as-of date is moved to **2027-01-12**:

- Loan C: installments 57 and 58 are past due, with DPD 42. The stage becomes `DELINQUENT`. AL-04 opens and AL-03 becomes `SUPERSEDED`. AL-07 stays open.
- Loan A: stays `PERFORMING`, because its ledger includes the 2027-01-01 payment. AL-08 stays open because the insurance expired on 2027-01-10.
- Loan B: stays `IN_DEFAULT` if default was approved earlier in the demo.

---

## 7. Synthetic document generation

`tools/generate_documents.py` reads `seed/loans/{A,B,C}/definition.json` and renders each document from an HTML template to PDF.

| Document | Pages | Contents |
|---|---|---|
| Promissory note | 3 | Loan number, parties, principal, rate, payment terms, late charge clause, default rate clause, prepayment, signatures |
| Loan agreement | 4 | Parties, loan amount, guarantors, collateral summary, covenants, reporting, insurance, events of default, cure period, notices section with addresses, governing law |
| Loan application | 2 | Borrower details, contacts, RM |
| Guaranty | 2 | Guarantor, limit, address, signature |
| Security agreement | 2 | Collateral description, UCC reference |
| Insurance certificate | 1 | Insured, carrier, policy, dates, loss payee, agent |
| Closing statement | 1 | Funding date, amount disbursed, fees |

Rules:

- Every page carries the footer "SYNTHETIC DATA. FOR DEMONSTRATION ONLY."
- The generator applies the planted items in section 6.3 only when the matching flag is set in the definition file.
- The text layer must be extractable. No scanned images.
- Ledger JSON for each loan lives in `seed/ledger/{loan_number}.json` and conforms to the schema in requirements section 10.3.

## 8. Demo script

About 12 minutes. Start with `make demo`, then open the web app and Mailpit.

| # | Acting user | Action | What the audience sees |
|---|---|---|---|
| 1 | Ops Analyst | Open Portfolio | Loans A and B with their stages and alert counts |
| 2 | Ops Analyst | New Intake. Upload Loan C's package without the guaranty, then submit | Documents classified, then `INCOMPLETE`: "Loan agreement names Okafor Family Holdings LLC as guarantor. No guaranty found." |
| 3 | Ops Analyst | Add the guaranty and resubmit | Package complete. Extraction runs |
| 4 | Ops Analyst | Data Review | Two flags: insured name mismatch, and grace period at 0.84 confidence. Clicking each opens the PDF page with the text highlighted |
| 5 | Ops Analyst | Confirm 10 days. Accept the insured name with the reason "Same entity, trade name variant". Activate | Loan C created. Schedule, stage, and alerts computed |
| 6 | RM | Open My Work | Loan C AL-03 and AL-07, and Loan A AL-08 |
| 7 | RM | Open Loan C's Loan 360 | `EARLY_DELINQUENCY`, 14 DPD, past due 9,785.64, payoff 1,092,849.63, balloon 1,079,183.97 in 76 days. Loan brief with sources |
| 8 | RM | Schedule tab | All 60 installments with the principal and interest split. Chart shows interest-heavy payments and the balloon spike. #50 marked `PAID_LATE`, #57 `PAST_DUE` |
| 9 | RM | On AL-03, Reach out to Hannah Okafor | Draft email citing 9,319.66 due 1 Dec 2026 and the 465.98 late charge. Fact check all green. Send |
| 10 | RM | Switch to Mailpit | The email has arrived. Back in ARIAL, AL-03 is `ACTIONED` and the email is on the communications timeline |
| 11 | RM | On AL-07, Log a call: `REACHED`, "Wants to discuss renewal in January" | Call logged on the timeline |
| 12 | Collections | Open My Work, then Loan B | `DEFAULT_REVIEW`, 105 DPD, past due 161,364.38, four prior contacts on the timeline |
| 13 | Collections | Initiate default | Pre-filled evidence and notice preview. Enter a reason and submit. Stage `DEFAULT_PENDING_APPROVAL`. Approve is not available to the initiator |
| 14 | Credit Officer | Open the pending case. Approve | Stage `IN_DEFAULT`. Notice PDF in Documents. AL-06 superseded. AL-10 opens |
| 15 | Collections | Mark notice sent: certified mail, 2026-12-15 | AL-10 closes |
| 16 | Any | (Optional) Set as-of to 2027-01-12 | Loan C moves to `DELINQUENT` with AL-04, as in section 6.4 |
| 17 | Auditor | Loan B audit timeline, then export | Every agent run, user action, alert change, and default step, in order |

## 9. Build order

Each feature goes through the full spec cycle: specify, clarify, plan, tasks, analyze, implement. Merge each feature before starting the next.

| Step | Feature | Delivers | Demo checkpoint |
|---|---|---|---|
| 0 | Repository bootstrap | Repo, CI, Compose, Postgres, Mailpit, the empty app shell, users and roles, audit log, clock, seed scaffolding, document generator | `make demo` opens an empty app. CI is green |
| 1 | F1 | Intake, agents AG-01 and AG-02, checks, Data Review, activation, ledger link, audit timeline | Steps 2 to 5 and step 17 |
| 2 | F2 | Domain engine (schedule, payments, delinquency, payoff), portfolio, Loan 360, contacts, schedule chart, payments, brief | Steps 1, 7, and 8. All expected values match |
| 3 | F3 | Stages and history, alert engine, work queue, outreach with fact check, Mailpit send, call logging, snooze and dismiss | Steps 6 and 9 to 11, and step 16 |
| 4 | F4 | Default eligibility, cases, notice template, maker-checker, notice-sent tracking | Steps 12 to 15 |
| 5 | Hardening | Playwright demo test, recorded LLM outputs, README and runbook, `v0.1.0-demo` tag | Full script passes unattended |

Within F2, build and test the domain engine against the fixtures before building any screen.

## 10. Definition of done

- [ ] `make demo` starts the database, API, web app, and Mailpit from a clean checkout, and loads Loans A and B.
- [ ] Loan C goes from upload to active through the web app, with both planted flags and the missing-guaranty stop appearing.
- [ ] Every figure in section 6 matches the application to the cent for all three loans.
- [ ] All three schedules match `fixtures/` to the cent.
- [ ] Stage histories match section 6.
- [ ] Open alerts match section 6, with no duplicates after repeated evaluation.
- [ ] An outreach email arrives in Mailpit and is logged, and its alert is `ACTIONED`.
- [ ] A draft containing an amount not in the facts payload cannot be sent without confirmation.
- [ ] Loan B's default can be initiated by collections, cannot be approved by the initiator, and is approved by the credit officer, producing a notice PDF with the values in section 6.2.
- [ ] Time travel to 2027-01-12 gives the results in section 6.4.
- [ ] The audit export for Loan B contains every step of the demo.
- [ ] `make test` passes with no live model calls. The domain package meets 95% line coverage.
- [ ] The Playwright test runs the demo script end to end.
- [ ] No agent output anywhere contains a credit or default recommendation.
- [ ] The repository meets the handover checklist in `05-repository-and-engineering-standards.md`.

## 11. Risks to the demo

| Risk | Mitigation |
|---|---|
| Live model latency or outage | `ARIAL_LLM_MODE=recorded` replays stored outputs for all three packages |
| Extraction varies between runs | Temperature 0, schema-validated output, recorded fixtures |
| A planted flag does not fire | Demo mode forces the confidence on the planted field |
| Date or rounding disagreement with a banker in the room | Every rule is written down (BR-201 to BR-208), and the schedule exports to CSV for checking |
| A question about real payment data | The ledger port and the production diagram show where the client's servicing source plugs in |
| The notice is mistaken for legal language | Footer on every page, and the template is labelled synthetic |
