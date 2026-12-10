# ARIAL POC Scope and Demo Data

Version 2.1. Adds seven seeded loans and a six-package intake queue to version 2.0.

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
- Sixteen synthetic loans: ten seeded into the portfolio, covering every journey stage, and six waiting in the intake queue (US-21). Each has a generated PDF package, recorded agent outputs and mock ledger data, all defined in `fixtures/`.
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

All sixteen loans are defined in `fixtures/seed/loans/<key>.json`, with ledgers in `fixtures/seed/ledger/`, recorded agent outputs in `fixtures/recorded-agent-outputs/`, full schedules in `fixtures/expected_schedule_loan_<key>.csv`, and every expected figure in `fixtures/expected_values_2026-12-15.json`. Where this document and those files differ, the files win.

| Key | Borrower | Loan no. | How it enters | Stage on 15 Dec 2026 | What it shows |
|---|---|---|---|---|---|
| A | Copperline Fabrication, Inc. | 4100-0231 | Seeded by `make seed` | Performing | Healthy loan with an insurance renewal due |
| B | Saguaro Ridge Logistics LLC | 4100-0388 | Seeded by `make seed` | Default review | 105 days past due, ready for default |
| D | Sonoran Solar Installers LLC | 4100-0452 | Seeded by `make seed` | Onboarding | Funded 1 Dec 2026; first payment not yet due |
| E | Red Rock Dental Group PC | 4100-0076 | Seeded by `make seed` | Maturing | All payments made; matures 1 Feb 2027 |
| F | Mesa Verde Coffee Roasters Inc. | 4100-0519 | Seeded by `make seed` | Early delinquency | 14 days late but inside a 15-day grace period, so no alert |
| G | Gila River Builders Supply Co. | 4100-0264 | Seeded by `make seed` | Delinquent | 44 days past due |
| H | Bajada Hospitality Group LLC | 4100-0197 | Seeded by `make seed` | Default pending approval | 136 days past due; default case awaiting a credit officer |
| I | Agua Fria Plastics Inc. | 4100-0141 | Seeded by `make seed` | In default | Default approved Aug 2026; notice sent |
| J | Ironwood Veterinary Partners LLC | 4100-0022 | Seeded by `make seed` | Paid off | Repaid in full at maturity on 1 Oct 2026 |
| K | Cholla Creek Farms LLC | 4100-0333 | Seeded by `make seed` | Delinquent | 75 days past due with a broken promise to pay |
| C | Verde Canyon Foods Co. | 4100-0117 | Intake queue | Early delinquency (after activation) | Scripted live intake: missing guaranty, two flags |
| L | Tonto Basin Timber Co. | 4100-0561 | Intake queue | Onboarding (after activation) | Clean package; first payment due 20 Dec 2026 |
| M | Superstition Brewing Company | 4100-0578 | Intake queue | Performing (after activation) | Stated installment on the note does not match the terms |
| N | Pinal Agritech LLC | 4100-0590 | Intake queue | Cannot be activated | Variable rate and Actual/360: not supported, cannot activate |
| O | Cave Creek Fitness Clubs Inc. | 4100-0603 | Intake queue | Performing (after activation) | Loan amount differs between note and agreement; insurance expired |
| P | Salt River Print Works Inc. | 4100-0615 | Intake queue | Performing (after activation) | Clean package with a balloon and two past late payments |

The ten seeded loans cover every journey stage in BR-301 at least once. `make seed` runs the real intake pipeline on each seeded package with recorded agent outputs, resolves any flags as user `seed`, and then loads the seeded communications (`fixtures/seed/activity.json`) and default cases (`fixtures/seed/default_cases.json`). Every step is audited.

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
3. The guaranty is held back from the queued package (`heldBackDocuments` in `fixtures/seed/loans/C.json`). Once the loan agreement is extracted and the guarantor identified, the intake goes to `INCOMPLETE` under BR-101. The guaranty then appears on the intake as a late-arriving file (FR-114).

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

### 6.5 Additional seeded loans

These seven loans join A and B in the portfolio at seed time, so that every journey stage has at least one loan.

#### Loan D: Sonoran Solar Installers LLC

Limited liability company (Arizona), NAICS 238210, 1880 Photon Way, Chandler, AZ 85226. Package: `PROMISSORY_NOTE`, `LOAN_AGREEMENT`, `LOAN_APPLICATION`, `GUARANTY`, `SECURITY_AGREEMENT`, `INSURANCE_CERTIFICATE`, `CLOSING_STATEMENT`.

| Term | Value |
|---|---|
| Note date | 2026-12-01 |
| Principal and rate | 850,000.00 at 7.40% (Fixed, 30/360) |
| Installments | 60 over 60 months from 2027-01-01, stated installment 16,991.89 |
| Maturity | 2031-12-01 |
| Late charge and grace | 5.00% after 10 days |
| Default rate increment, cure period | +4.00%, 10 days |
| Primary contact | Maya Castillo, CEO, maya.castillo@sonoransolar.example |
| Guarantor | Maya Castillo, individual, unlimited |
| Insurance | Desert Mutual Insurance Co., CP-801447, expires 2027-11-15 |

**Ledger:** 0 installment payments dated on or before 15 Dec 2026 (further payments are dated after 15 Dec 2026, so moving the as-of date forward keeps the loan current). Exact transactions are in `fixtures/seed/ledger/4100-0452.json`.

**Expected on 15 Dec 2026**

| Figure | Value |
|---|---|
| Stage, DPD | Onboarding, 0 |
| Outstanding principal | 850,000.00 (0.00% repaid) |
| Total past due | 0.00 |
| Late installments, last 12 months | 0 (charges assessed 0.00, paid 0.00) |
| Payoff estimate | 852,446.08 (per diem 174.72 x 14 days = 2,446.08) |
| Next installment | #1 on 1 Jan 2027: 16,991.89 = interest 5,241.67 (30.85%) + principal 11,750.22 (69.15%) |
| Final installment | #60 on 1 Dec 2031: 16,992.20 |
| Days to maturity | 1812 |
| Open alerts | AL-01 (due 20 Dec 2026) |

**Stage history:** Onboarding from 1 Dec 2026.

#### Loan E: Red Rock Dental Group PC

Professional corporation (Arizona), NAICS 621210, 77 Canyon Smile Blvd, Sedona, AZ 86336. Package: `PROMISSORY_NOTE`, `LOAN_AGREEMENT`, `LOAN_APPLICATION`, `SECURITY_AGREEMENT`, `INSURANCE_CERTIFICATE`.

| Term | Value |
|---|---|
| Note date | 2022-01-20 |
| Principal and rate | 400,000.00 at 6.25% (Fixed, 30/360) |
| Installments | 60 over 60 months from 2022-03-01, stated installment 7,779.70 |
| Maturity | 2027-02-01 |
| Late charge and grace | 5.00% after 10 days |
| Default rate increment, cure period | +4.00%, 10 days |
| Primary contact | Alan Whitehorse, Managing Dentist, alan.whitehorse@redrockdental.example |
| Guarantor | None |
| Insurance | Grand Mesa Insurance Co., PL-55210, expires 2027-03-01 |

**Ledger:** 58 installment payments dated on or before 15 Dec 2026 (further payments are dated after 15 Dec 2026, so moving the as-of date forward keeps the loan current). Exact transactions are in `fixtures/seed/ledger/4100-0076.json`.

**Expected on 15 Dec 2026**

| Figure | Value |
|---|---|
| Stage, DPD | Maturing, 0 |
| Outstanding principal | 15,438.97 (96.14% repaid) |
| Total past due | 0.00 |
| Late installments, last 12 months | 0 (charges assessed 0.00, paid 0.00) |
| Payoff estimate | 15,476.49 (per diem 2.68 x 14 days = 37.52) |
| Next installment | #59 on 1 Jan 2027: 7,779.70 = interest 80.41 (1.03%) + principal 7,699.29 (98.97%) |
| Final installment | #60 on 1 Feb 2027: 7,779.99 |
| Days to maturity | 48 |
| Open alerts | AL-07 (due 3 Dec 2026) |

**Stage history:** Onboarding from 20 Jan 2022; Performing from 1 Mar 2022; Maturing from 3 Nov 2026.

#### Loan F: Mesa Verde Coffee Roasters Inc.

Corporation (Arizona), NAICS 311920, 512 Roastery Ln, Flagstaff, AZ 86001. Package: `PROMISSORY_NOTE`, `LOAN_AGREEMENT`, `LOAN_APPLICATION`, `SECURITY_AGREEMENT`, `INSURANCE_CERTIFICATE`.

| Term | Value |
|---|---|
| Note date | 2025-03-28 |
| Principal and rate | 300,000.00 at 8.00% (Fixed, 30/360) |
| Installments | 48 over 48 months from 2025-05-01, stated installment 7,323.88 |
| Maturity | 2029-04-01 |
| Late charge and grace | 5.00% after 15 days |
| Default rate increment, cure period | +4.00%, 10 days |
| Primary contact | Theo Nakamura, Owner, theo.nakamura@mesaverdecoffee.example |
| Guarantor | None |
| Insurance | Copper State Insurance Group, BOP-22871, expires 2027-04-15 |

**Ledger:** 19 installment payments dated on or before 15 Dec 2026. Exact transactions are in `fixtures/seed/ledger/4100-0519.json`.

**Expected on 15 Dec 2026**

| Figure | Value |
|---|---|
| Stage, DPD | Early delinquency, 14 |
| Outstanding principal | 192,541.55 (35.82% repaid) |
| Total past due | 7,323.88 installments + 0.00 late charges = 7,323.88 |
| Late installments, last 12 months | 0 (charges assessed 0.00, paid 0.00) |
| Payoff estimate | 194,424.22 (per diem 42.79 x 14 days = 599.06) |
| Next installment | #21 on 1 Jan 2027: 7,323.88 = interest 1,243.34 (16.98%) + principal 6,080.54 (83.02%) |
| Final installment | #48 on 1 Apr 2029: 7,323.72 |
| Days to maturity | 838 |
| Open alerts | None |

**Stage history:** Onboarding from 28 Mar 2025; Performing from 1 May 2025; Early delinquency from 2 Dec 2026.

#### Loan G: Gila River Builders Supply Co.

Corporation (Arizona), NAICS 444190, 3100 Lumber Yard Rd, Casa Grande, AZ 85122. Package: `PROMISSORY_NOTE`, `LOAN_AGREEMENT`, `LOAN_APPLICATION`, `GUARANTY`, `SECURITY_AGREEMENT`, `INSURANCE_CERTIFICATE`.

| Term | Value |
|---|---|
| Note date | 2023-12-15 |
| Principal and rate | 1,800,000.00 at 7.75% (Fixed, 30/360) |
| Installments | 84 over 84 months from 2024-02-01, stated installment 27,831.52 |
| Maturity | 2031-01-01 |
| Late charge and grace | 5.00% after 10 days |
| Default rate increment, cure period | +4.00%, 10 days |
| Primary contact | Victor Salazar, President, victor.salazar@gilariversupply.example |
| Guarantor | Salazar Holdings LLC, entity, limited to $900,000.00 |
| Insurance | Copper State Insurance Group, GL-90314, expires 2027-06-01 |

**Ledger:** 33 installment payments dated on or before 15 Dec 2026. Exact transactions are in `fixtures/seed/ledger/4100-0264.json`.

**Expected on 15 Dec 2026**

| Figure | Value |
|---|---|
| Stage, DPD | Delinquent, 44 |
| Outstanding principal | 1,206,046.94 (33.00% repaid) |
| Total past due | 55,663.04 installments + 2,783.16 late charges = 58,446.20 |
| Late installments, last 12 months | 2 (charges assessed 2,783.16, paid 0.00) |
| Payoff estimate | 1,227,913.72 (per diem 259.64 x 14 days = 3,634.96) |
| Next installment | #36 on 1 Jan 2027: 27,831.52 = interest 7,529.34 (27.05%) + principal 20,302.18 (72.95%) |
| Final installment | #84 on 1 Jan 2031: 27,830.98 |
| Days to maturity | 1478 |
| Open alerts | AL-04 (due 15 Dec 2026) |

**Stage history:** Onboarding from 15 Dec 2023; Performing from 1 Feb 2024; Early delinquency from 2 Nov 2026; Delinquent from 1 Dec 2026.

**Seeded communications:** 14 Nov 2026 email (sent); 3 Dec 2026 call (reached).

#### Loan H: Bajada Hospitality Group LLC

Limited liability company (Arizona), NAICS 721110, 15 Bajada Pkwy, Tucson, AZ 85745. Package: `PROMISSORY_NOTE`, `LOAN_AGREEMENT`, `LOAN_APPLICATION`, `GUARANTY`, `SECURITY_AGREEMENT`, `INSURANCE_CERTIFICATE`.

| Term | Value |
|---|---|
| Note date | 2024-04-25 |
| Principal and rate | 3,200,000.00 at 7.90% (Fixed, 30/360) |
| Installments | 84 over 84 months from 2024-06-01, stated installment 49,716.61 |
| Maturity | 2031-05-01 |
| Late charge and grace | 5.00% after 10 days |
| Default rate increment, cure period | +5.00%, 10 days |
| Primary contact | Marco Villanueva, Managing Member, marco.villanueva@bajadahospitality.example |
| Guarantor | Marco Villanueva, individual, unlimited |
| Insurance | Desert Mutual Insurance Co., HSP-44120, expires 2027-05-01 |

**Ledger:** 26 installment payments dated on or before 15 Dec 2026. Exact transactions are in `fixtures/seed/ledger/4100-0197.json`.

**Expected on 15 Dec 2026**

| Figure | Value |
|---|---|
| Stage, DPD | Default pending approval, 136 |
| Outstanding principal | 2,390,448.27 (25.30% repaid) |
| Total past due | 248,583.05 installments + 12,429.15 late charges = 261,012.20 |
| Late installments, last 12 months | 5 (charges assessed 12,429.15, paid 0.00) |
| Payoff estimate | 2,486,655.24 (per diem 524.57 x 14 days = 7,343.98) |
| Next installment | #32 on 1 Jan 2027: 49,716.61 = interest 14,603.80 (29.37%) + principal 35,112.81 (70.63%) |
| Final installment | #84 on 1 May 2031: 49,716.25 |
| Days to maturity | 1598 |
| Open alerts | AL-06 (due 15 Dec 2026) |

**Stage history:** Onboarding from 25 Apr 2024; Performing from 1 Jun 2024; Early delinquency from 2 Aug 2026; Delinquent from 31 Aug 2026; Default review from 30 Oct 2026; Default pending approval from 11 Dec 2026.

**Seeded default case:** initiated 11 Dec 2026 by u-col-01, pending approval. Reason: "136 days past due, five installments missed. Borrower asked for forbearance in October but sent no proposal, and has not answered since 2 Dec."

**Seeded communications:** 12 Aug 2026 email (sent); 3 Sep 2026 email (sent); 15 Oct 2026 call (reached); 4 Nov 2026 email (sent); 2 Dec 2026 call (no answer).

#### Loan I: Agua Fria Plastics Inc.

Corporation (Arizona), NAICS 326199, 6400 Extrusion Ave, Glendale, AZ 85301. Package: `PROMISSORY_NOTE`, `LOAN_AGREEMENT`, `LOAN_APPLICATION`, `GUARANTY`, `SECURITY_AGREEMENT`, `INSURANCE_CERTIFICATE`.

| Term | Value |
|---|---|
| Note date | 2023-03-30 |
| Principal and rate | 1,500,000.00 at 8.25% (Fixed, 30/360) |
| Installments | 60 over 60 months from 2023-05-01, stated installment 30,594.38 |
| Maturity | 2028-04-01 |
| Late charge and grace | 5.00% after 10 days |
| Default rate increment, cure period | +5.00%, 10 days |
| Primary contact | Gordon Haas, CEO, gordon.haas@aguafriaplastics.example |
| Guarantor | Haas Family Trust, entity, limited to $750,000.00 |
| Insurance | Copper State Insurance Group, PRP-33018, expires 2027-01-01 |

**Ledger:** 35 installment payments dated on or before 15 Dec 2026. Exact transactions are in `fixtures/seed/ledger/4100-0141.json`.

**Expected on 15 Dec 2026**

| Figure | Value |
|---|---|
| Stage, DPD | In default, 258 |
| Outstanding principal | 700,534.05 (53.30% repaid) |
| Total past due | 275,349.42 installments + 13,767.48 late charges = 289,116.90 |
| Late installments, last 12 months | 9 (charges assessed 13,767.48, paid 0.00) |
| Payoff estimate | 753,411.12 (per diem 160.54 x 14 days = 2,247.56) |
| Next installment | #45 on 1 Jan 2027: 30,594.38 = interest 3,176.57 (10.38%) + principal 27,417.81 (89.62%) |
| Final installment | #60 on 1 Apr 2028: 30,594.18 |
| Days to maturity | 473 |
| Open alerts | AL-08 (due 1 Jan 2027) |

**Stage history:** Onboarding from 30 Mar 2023; Performing from 1 May 2023; Early delinquency from 2 Apr 2026; Delinquent from 1 May 2026; Default review from 30 Jun 2026; Default pending approval from 3 Aug 2026; In default from 5 Aug 2026.

**Seeded default case:** initiated 3 Aug 2026 by u-col-01, approved 5 Aug 2026 by u-co-01, notice sent 6 Aug 2026 by certified mail. Reason: "124 days past due, four installments missed. Borrower disputes late charges and offered no repayment plan."

**Seeded communications:** 14 May 2026 email (sent); 7 Jul 2026 call (dispute).

#### Loan J: Ironwood Veterinary Partners LLC

Limited liability company (Arizona), NAICS 541940, 230 Ironwood Dr, Scottsdale, AZ 85259. Package: `PROMISSORY_NOTE`, `LOAN_AGREEMENT`, `LOAN_APPLICATION`, `SECURITY_AGREEMENT`, `INSURANCE_CERTIFICATE`.

| Term | Value |
|---|---|
| Note date | 2023-10-05 |
| Principal and rate | 250,000.00 at 6.75% (Fixed, 30/360) |
| Installments | 36 over 36 months from 2023-11-01, stated installment 7,690.73 |
| Maturity | 2026-10-01 |
| Late charge and grace | 5.00% after 10 days |
| Default rate increment, cure period | +4.00%, 10 days |
| Primary contact | Kira Holm, Managing Partner, kira.holm@ironwoodvet.example |
| Guarantor | None |
| Insurance | Grand Mesa Insurance Co., VET-7781, expires 2026-10-01 |

**Ledger:** 36 installment payments dated on or before 15 Dec 2026. Exact transactions are in `fixtures/seed/ledger/4100-0022.json`.

**Expected on 15 Dec 2026**

| Figure | Value |
|---|---|
| Stage, DPD | Paid off, 0 |
| Outstanding principal | 0.00 (100.00% repaid) |
| Total past due | 0.00 |
| Late installments, last 12 months | 0 (charges assessed 0.00, paid 0.00) |
| Payoff estimate | 0.00 (per diem 0.00 x 75 days = 0.00) |
| Next installment | None |
| Final installment | #36 on 1 Oct 2026: 7,690.70 |
| Days to maturity | -75 |
| Open alerts | None |

**Stage history:** Onboarding from 5 Oct 2023; Performing from 1 Nov 2023; Early delinquency from 2 Apr 2026; Performing from 9 Apr 2026; Maturing from 3 Jul 2026; Paid off from 1 Oct 2026.

#### Loan K: Cholla Creek Farms LLC

Limited liability company (Arizona), NAICS 111219, 9800 W Cholla Rd, Buckeye, AZ 85326. Package: `PROMISSORY_NOTE`, `LOAN_AGREEMENT`, `LOAN_APPLICATION`, `GUARANTY`, `SECURITY_AGREEMENT`, `INSURANCE_CERTIFICATE`.

| Term | Value |
|---|---|
| Note date | 2024-08-20 |
| Principal and rate | 950,000.00 at 7.10% (Fixed, 30/360) |
| Installments | 84 over 84 months from 2024-10-01, stated installment 14,384.53 |
| Maturity | 2031-09-01 |
| Late charge and grace | 5.00% after 10 days |
| Default rate increment, cure period | +4.00%, 10 days |
| Primary contact | Ruth Ellison, Managing Member, ruth.ellison@chollacreekfarms.example |
| Guarantor | Ruth Ellison, individual, unlimited |
| Insurance | Grand Mesa Insurance Co., FARM-1182, expires 2027-02-01 |

**Ledger:** 24 installment payments dated on or before 15 Dec 2026. Exact transactions are in `fixtures/seed/ledger/4100-0333.json`.

**Expected on 15 Dec 2026**

| Figure | Value |
|---|---|
| Stage, DPD | Delinquent, 75 |
| Outstanding principal | 724,719.48 (23.71% repaid) |
| Total past due | 43,153.59 installments + 2,157.69 late charges = 45,311.28 |
| Late installments, last 12 months | 3 (charges assessed 2,157.69, paid 0.00) |
| Payoff estimate | 741,562.39 (per diem 142.93 x 14 days = 2,001.02) |
| Next installment | #28 on 1 Jan 2027: 14,384.53 = interest 4,107.65 (28.56%) + principal 10,276.88 (71.44%) |
| Final installment | #84 on 1 Sep 2031: 14,384.59 |
| Days to maturity | 1721 |
| Open alerts | AL-05 (due 15 Dec 2026); AL-09 (due 15 Dec 2026) |

**Stage history:** Onboarding from 20 Aug 2024; Performing from 1 Oct 2024; Early delinquency from 2 Oct 2026; Delinquent from 31 Oct 2026.

**Seeded communications:** 14 Oct 2026 email (sent); 3 Nov 2026 call (reached); 20 Nov 2026 call (promise to pay).

### 6.6 Intake queue packages

These packages wait in the intake queue (US-21). Loan C is described in section 6.3. The queue lists them newest first:

| Package | Received | From | Note shown |
|---|---|---|---|
| Verde Canyon Foods Co. | 2026-12-14 | Closing team (Tempe) | Guaranty to follow from borrower counsel |
| Tonto Basin Timber Co. | 2026-12-14 | Closing team (Payson) | New money, first payment 20 Dec |
| Superstition Brewing Company | 2026-12-12 | Portfolio acquisition batch 7 |  |
| Pinal Agritech LLC | 2026-12-11 | Portfolio acquisition batch 7 |  |
| Cave Creek Fitness Clubs Inc. | 2026-12-10 | Portfolio acquisition batch 7 |  |
| Salt River Print Works Inc. | 2026-12-09 | Portfolio acquisition batch 7 |  |

The queue does not tell the reviewer which packages contain problems.

#### Loan L: Tonto Basin Timber Co.

Corporation (Arizona), NAICS 321113, 75 Sawmill Rd, Payson, AZ 85541. Package: `PROMISSORY_NOTE`, `LOAN_AGREEMENT`, `LOAN_APPLICATION`, `SECURITY_AGREEMENT`, `INSURANCE_CERTIFICATE`.

| Term | Value |
|---|---|
| Note date | 2026-11-18 |
| Principal and rate | 640,000.00 at 7.60% (Fixed, 30/360) |
| Installments | 60 over 60 months from 2026-12-20, stated installment 12,854.72 |
| Maturity | 2031-11-20 |
| Late charge and grace | 5.00% after 10 days |
| Default rate increment, cure period | +4.00%, 10 days |
| Primary contact | Owen Begay, President, owen.begay@tontotimber.example |
| Guarantor | None |
| Insurance | Desert Mutual Insurance Co., CP-812090, expires 2027-11-01 |

**Ledger:** 0 installment payments dated on or before 15 Dec 2026 (further payments are dated after 15 Dec 2026, so moving the as-of date forward keeps the loan current). Exact transactions are in `fixtures/seed/ledger/4100-0561.json`.

**Expected on 15 Dec 2026** (activated that day)

| Figure | Value |
|---|---|
| Stage, DPD | Onboarding, 0 |
| Outstanding principal | 640,000.00 (0.00% repaid) |
| Total past due | 0.00 |
| Late installments, last 12 months | 0 (charges assessed 0.00, paid 0.00) |
| Payoff estimate | 643,647.97 (per diem 135.11 x 27 days = 3,647.97) |
| Next installment | #1 on 20 Dec 2026: 12,854.72 = interest 4,053.33 (31.53%) + principal 8,801.39 (68.47%) |
| Final installment | #60 on 20 Nov 2031: 12,854.85 |
| Days to maturity | 1801 |
| Open alerts | AL-01 (due 20 Dec 2026); AL-02 (due 17 Dec 2026) |

**Stage history:** Onboarding from 18 Nov 2026.

#### Loan M: Superstition Brewing Company

Corporation (Arizona), NAICS 312120, 1 Apache Trail Ave, Apache Junction, AZ 85120. Package: `PROMISSORY_NOTE`, `LOAN_AGREEMENT`, `LOAN_APPLICATION`, `GUARANTY`, `SECURITY_AGREEMENT`, `INSURANCE_CERTIFICATE`.

| Term | Value |
|---|---|
| Note date | 2025-08-12 |
| Principal and rate | 1,100,000.00 at 6.90% (Fixed, 30/360) |
| Installments | 84 over 84 months from 2025-10-01, stated installment 16,458.23 |
| Maturity | 2032-09-01 |
| Late charge and grace | 5.00% after 10 days |
| Default rate increment, cure period | +4.00%, 10 days |
| Primary contact | Lauren Fisk, CEO, lauren.fisk@superstitionbrewing.example |
| Guarantor | Lauren Fisk, individual, limited to $550,000.00 |
| Insurance | Grand Mesa Insurance Co., BRW-60122, expires 2027-08-01 |

**Expected at intake:** `INSTALLMENT_MISMATCH` on `PROMISSORY_NOTE.stated_installment`.
The reviewer corrects the stated installment to 16,548.23, which clears the flag. The figures below assume that correction.

**Ledger:** 15 installment payments dated on or before 15 Dec 2026 (further payments are dated after 15 Dec 2026, so moving the as-of date forward keeps the loan current). Exact transactions are in `fixtures/seed/ledger/4100-0578.json`.

**Expected on 15 Dec 2026** (activated that day)

| Figure | Value |
|---|---|
| Stage, DPD | Performing, 0 |
| Outstanding principal | 940,322.80 (14.52% repaid) |
| Total past due | 0.00 |
| Late installments, last 12 months | 0 (charges assessed 0.00, paid 0.00) |
| Payoff estimate | 942,846.02 (per diem 180.23 x 14 days = 2,523.22) |
| Next installment | #16 on 1 Jan 2027: 16,548.23 = interest 5,406.86 (32.67%) + principal 11,141.37 (67.33%) |
| Final installment | #84 on 1 Sep 2032: 16,547.94 |
| Days to maturity | 2087 |
| Open alerts | None |

**Stage history:** Onboarding from 12 Aug 2025; Performing from 1 Oct 2025.

#### Loan N: Pinal Agritech LLC

Limited liability company (Arizona), NAICS 115112, 2020 Irrigation Way, Maricopa, AZ 85138. Package: `PROMISSORY_NOTE`, `LOAN_AGREEMENT`, `LOAN_APPLICATION`, `SECURITY_AGREEMENT`, `INSURANCE_CERTIFICATE`.

| Term | Value |
|---|---|
| Note date | 2025-11-03 |
| Principal and rate | 2,000,000.00 at 7.05% (Variable (1-month SOFR + 2.75%), Actual/360) |
| Installments | 60 over 60 months from 2025-12-01, stated installment 39,649.59 |
| Maturity | 2030-11-01 |
| Late charge and grace | 5.00% after 10 days |
| Default rate increment, cure period | +4.00%, 10 days |
| Primary contact | Hector Ruiz, Managing Member, hector.ruiz@pinalagritech.example |
| Guarantor | None |
| Insurance | Copper State Insurance Group, AG-40552, expires 2027-11-01 |

**Expected at intake:** two `UNSUPPORTED` flags (BR-104), on rate type and on day count. Activation stays blocked. There are no expected loan figures.

#### Loan O: Cave Creek Fitness Clubs Inc.

Corporation (Arizona), NAICS 713940, 6200 E Cave Creek Rd, Cave Creek, AZ 85331. Package: `PROMISSORY_NOTE`, `LOAN_AGREEMENT`, `LOAN_APPLICATION`, `SECURITY_AGREEMENT`, `INSURANCE_CERTIFICATE`, `CLOSING_STATEMENT`.

| Term | Value |
|---|---|
| Note date | 2024-05-10 |
| Principal and rate | 1,150,000.00 at 7.35% (Fixed, 30/360) |
| Installments | 72 over 72 months from 2024-07-01, stated installment 19,800.20 |
| Maturity | 2030-06-01 |
| Late charge and grace | 5.00% after 10 days |
| Default rate increment, cure period | +4.00%, 10 days |
| Primary contact | Jordan Blake, President, jordan.blake@cavecreekfitness.example |
| Guarantor | None |
| Insurance | Copper State Insurance Group, FIT-77310, expires 2026-12-01 |

**Expected at intake:** `AMOUNT_MISMATCH` on `LOAN_AGREEMENT.loan_amount`.
The reviewer corrects the agreement's loan amount to 1,150,000.00, which clears the flag. The figures below assume that correction.

**Ledger:** 30 installment payments dated on or before 15 Dec 2026 (further payments are dated after 15 Dec 2026, so moving the as-of date forward keeps the loan current). Exact transactions are in `fixtures/seed/ledger/4100-0603.json`.

**Expected on 15 Dec 2026** (activated that day)

| Figure | Value |
|---|---|
| Stage, DPD | Performing, 0 |
| Outstanding principal | 731,292.57 (36.41% repaid) |
| Total past due | 0.00 |
| Late installments, last 12 months | 0 (charges assessed 0.00, paid 0.00) |
| Payoff estimate | 733,382.91 (per diem 149.31 x 14 days = 2,090.34) |
| Next installment | #31 on 1 Jan 2027: 19,800.20 = interest 4,479.17 (22.62%) + principal 15,321.03 (77.38%) |
| Final installment | #72 on 1 Jun 2030: 19,800.45 |
| Days to maturity | 1264 |
| Open alerts | AL-08 (due 1 Dec 2026) |

**Stage history:** Onboarding from 10 May 2024; Performing from 1 Jul 2024.

#### Loan P: Salt River Print Works Inc.

Corporation (Arizona), NAICS 323111, 880 Press Ave, Tempe, AZ 85281. Package: `PROMISSORY_NOTE`, `LOAN_AGREEMENT`, `LOAN_APPLICATION`, `GUARANTY`, `SECURITY_AGREEMENT`, `INSURANCE_CERTIFICATE`, `CLOSING_STATEMENT`.

| Term | Value |
|---|---|
| Note date | 2023-06-22 |
| Principal and rate | 720,000.00 at 7.15% (Fixed, 30/360) |
| Installments | 60 over 180 months from 2023-08-01, stated installment 6,532.09, balloon at maturity |
| Maturity | 2028-07-01 |
| Late charge and grace | 5.00% after 10 days |
| Default rate increment, cure period | +4.00%, 10 days |
| Primary contact | Gabriel Stone, Owner, gabriel.stone@saltriverprint.example |
| Guarantor | Gabriel Stone, individual, unlimited |
| Insurance | Grand Mesa Insurance Co., PRT-21004, expires 2027-09-01 |

**Ledger:** 41 installment payments dated on or before 15 Dec 2026 (further payments are dated after 15 Dec 2026, so moving the as-of date forward keeps the loan current). Exact transactions are in `fixtures/seed/ledger/4100-0615.json`.

**Expected on 15 Dec 2026** (activated that day)

| Figure | Value |
|---|---|
| Stage, DPD | Performing, 0 |
| Outstanding principal | 616,221.06 (14.41% repaid) |
| Total past due | 0.00 installments + 326.60 late charges = 326.60 |
| Late installments, last 12 months | 2 (charges assessed 653.20, paid 326.60) |
| Payoff estimate | 618,261.12 (per diem 122.39 x 14 days = 1,713.46) |
| Next installment | #42 on 1 Jan 2027: 6,532.09 = interest 3,671.65 (56.21%) + principal 2,860.44 (43.79%) |
| Final installment | #60 on 1 Jul 2028: 565,389.57 (balloon) |
| Days to maturity | 564 |
| Open alerts | None |

**Stage history:** Onboarding from 22 Jun 2023; Performing from 1 Aug 2023; Early delinquency from 2 Jul 2026; Performing from 14 Jul 2026; Early delinquency from 2 Oct 2026; Performing from 12 Oct 2026.

---

## 7. Synthetic document generation

`tools/generate_documents.py` reads `fixtures/seed/loans/<key>.json` for all sixteen loans and renders each document from an HTML template to PDF. The text it prints for each field must equal the `source_text` in `fixtures/recorded-agent-outputs/<key>/<DOC_TYPE>.json`, so recorded and live extraction see the same words.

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
| 1 | Ops Analyst | Open Portfolio | Ten seeded loans with at least one in every journey stage, and a banner showing six packages ready to intake |
| 2 | Ops Analyst | Open the intake queue. Start Verde Canyon Foods Co. (six PDFs; the guaranty is held back), then submit | Documents classified, then `INCOMPLETE`: "Loan agreement names Okafor Family Holdings LLC as guarantor. No guaranty found." |
| 3 | Ops Analyst | Add the late-arriving guaranty and resubmit | Package complete. Extraction runs |
| 4 | Ops Analyst | Data Review | Two flags: insured name mismatch, and grace period at 0.84 confidence. Clicking each opens the PDF page with the text highlighted |
| 5 | Ops Analyst | Confirm 10 days. Accept the insured name with the reason "Same entity, trade name variant". Activate | Loan C created. Schedule, stage, and alerts computed |
| 6 | RM | Open My Work | The RM's alerts across the portfolio, including Loan C's AL-03 and AL-07 and Loan A's AL-08 |
| 7 | RM | Open Loan C's Loan 360 | `EARLY_DELINQUENCY`, 14 DPD, past due 9,785.64, payoff 1,092,849.63, balloon 1,079,183.97 in 76 days. Loan brief with sources |
| 8 | RM | Schedule tab | All 60 installments with the principal and interest split. Chart shows interest-heavy payments and the balloon spike. #50 marked `PAID_LATE`, #57 `PAST_DUE` |
| 9 | RM | On AL-03, Reach out to Hannah Okafor | Draft email citing 9,319.66 due 1 Dec 2026 and the 465.98 late charge. Fact check all green. Send |
| 10 | RM | Switch to Mailpit | The email has arrived. Back in ARIAL, AL-03 is `ACTIONED` and the email is on the communications timeline |
| 11 | RM | On AL-07, Log a call: `REACHED`, "Wants to discuss renewal in January" | Call logged on the timeline |
| 12 | Collections | Open My Work, then Loan B | `DEFAULT_REVIEW`, 105 DPD, past due 161,364.38, four prior contacts on the timeline |
| 13 | Collections | Initiate default | Pre-filled evidence and notice preview. Enter a reason and submit. Stage `DEFAULT_PENDING_APPROVAL`. Approve is not available to the initiator |
| 14 | Credit Officer | Open My Work: two pending cases (Loan H, seeded, and Loan B). Open Loan B's case. Approve | Stage `IN_DEFAULT`. Notice PDF in Documents. AL-06 superseded. AL-10 opens |
| 15 | Collections | Mark notice sent: certified mail, 2026-12-15 | AL-10 closes |
| 16 | Any | (Optional) Set as-of to 2027-01-12 | Loan C moves to `DELINQUENT` with AL-04, as in section 6.4 |
| 17 | Auditor | Loan B audit timeline, then export | Every agent run, user action, alert change, and default step, in order |
| 18 | Ops Analyst | (Optional) Start Superstition Brewing Company from the queue | One flag: stated installment differs from the computed 16,548.23. Correct it, activate: `PERFORMING` |
| 19 | Ops Analyst | (Optional) Start Pinal Agritech LLC from the queue | Two `UNSUPPORTED` flags. Activate stays disabled |

## 9. Build order

Each feature goes through the full spec cycle: specify, clarify, plan, tasks, analyze, implement. Merge each feature before starting the next.

| Step | Feature | Delivers | Demo checkpoint |
|---|---|---|---|
| 0 | Repository bootstrap | Repo, CI, Compose, Postgres, Mailpit, the empty app shell, users and roles, audit log, clock, seed scaffolding, document generator | `make demo` opens an empty app. CI is green |
| 1 | F1 | Intake queue, intake, agents AG-01 and AG-02, checks, Data Review, activation, ledger link, audit timeline | Steps 2 to 5, 17, 18 and 19 |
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
- [ ] The portfolio shows the ten seeded loans after `make seed`, with at least one loan in every journey stage.
- [ ] The intake queue lists the six packages in section 6.6, and each can be started once.
- [ ] All sixteen schedules match `fixtures/expected_schedule_loan_<key>.csv` to the cent.
- [ ] Every figure in `fixtures/expected_values_2026-12-15.json` matches the application, for every loan that can be activated.
- [ ] Packages M, N and O raise exactly the flags in section 6.6. N cannot be activated.

## 11. Risks to the demo

| Risk | Mitigation |
|---|---|
| Live model latency or outage | `ARIAL_LLM_MODE=recorded` replays stored outputs for all three packages |
| Extraction varies between runs | Temperature 0, schema-validated output, recorded fixtures |
| A planted flag does not fire | Demo mode forces the confidence on the planted field |
| Date or rounding disagreement with a banker in the room | Every rule is written down (BR-201 to BR-208), and the schedule exports to CSV for checking |
| A question about real payment data | The ledger port and the production diagram show where the client's servicing source plugs in |
| The notice is mistaken for legal language | Footer on every page, and the template is labelled synthetic |
