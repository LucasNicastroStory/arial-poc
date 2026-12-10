# Data Model: F2 Loan 360 Workspace

Migration `0003_loan360`. Computed figures are never stored.

## default_cases (new; read-only in F2, written by F4)

| Column | Type | Rules |
|---|---|---|
| id | uuid | PK |
| loan_id | uuid | FK loans, not null |
| status | text | `PENDING_APPROVAL`, `APPROVED`, `REJECTED`, `WITHDRAWN` (BR-403) |
| reason | text | not null, at least 3 characters |
| initiated_by | text | FK users |
| initiated_on | date | business date (the as-of date when initiated) |
| decided_by | text | FK users, null until decided |
| decided_on | date | null until decided |
| decision_reason | text | null until decided |
| notice_sent_on | date | null until marked sent |
| notice_method | text | null until marked sent |
| created_at | timestamptz | |

A partial unique index allows at most one `PENDING_APPROVAL` or `APPROVED` case per loan.

## loan_briefs (new)

| Column | Type | Rules |
|---|---|---|
| id | uuid | PK |
| loan_id | uuid | FK loans |
| facts_hash | text | SHA-256 of the canonical facts payload; unique with loan_id |
| as_of | date | |
| points | jsonb | `[{text, sources: [{kind, ref, label}]}]`, 5 to 8 entries |
| dropped | jsonb | points removed by the fact check, with the unmatched values |
| model_id, model_version, prompt_version | text | `template` / `template` / `ag03-brief-v1` in recorded mode |
| created_at | timestamptz | |

## contacts (changed)

| Column | Type | Rules |
|---|---|---|
| origin | text | `EXTRACTED` (from activation) or `USER` (added); default `EXTRACTED` |
| original | jsonb | extracted values before the first edit; null until edited; never changed after |
| updated_by | text | FK users, null until edited |
| updated_at | timestamptz | null until edited |

Email, when present, must end in `.example` (check constraint).

## Computed (domain, not stored)

- `Txn`: id, effective_date, type (`INSTALLMENT_PAYMENT`, `LATE_CHARGE_PAYMENT`), amount, installment.
- `ServicingTerms`: principal, annual rate, grace days, late charge percent, maturity, funding date, default rate increment, balloon.
- `AppliedInstallment`: the scheduled installment plus interest and principal applied, paid date, days late, status (BR-203), late charge assessed and paid (BR-206), balloon flag.
- `Snapshot`: every figure in 04 section 6 (see `domain/servicing.py`).
- `CaseDates` and the stage (BR-301).

## Facts payload (brief input)

Canonical JSON with: loan number, borrower, as-of date, stage, DPD and bucket, original and
outstanding principal, percent repaid, rate and default rate, next installment (number, date,
amount), total past due with its parts, late charges, payoff, maturity date and days to maturity,
balloon amount, guarantors, collateral summary, insurance carrier and expiry, RM name, ledger
found, and a list of attention items (past-due installments, insurance expiring within 30 days,
maturity within 90 days, pending or approved default case). Every value is a string formatted as
the brief will print it.
