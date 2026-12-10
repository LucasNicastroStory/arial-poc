# Data Model: F1 Document Intake and Loan Activation

Migration `0002_intake` adds the tables below to F0's `users`. Money is `NUMERIC(18,2)`, rates are
`NUMERIC(9,6)`, timestamps are UTC `timestamptz`, and every primary key is a UUID unless noted.

## Intake lifecycle

```mermaid
stateDiagram-v2
    [*] --> UPLOADED
    UPLOADED --> CLASSIFYING: submit
    CLASSIFYING --> CLASSIFICATION_REVIEW: a classification below 0.80 (BR-102)
    CLASSIFICATION_REVIEW --> CLASSIFYING: types confirmed
    CLASSIFYING --> INCOMPLETE: required document missing (BR-101)
    CLASSIFYING --> EXTRACTING: package complete
    INCOMPLETE --> CLASSIFYING: files added and resubmitted (new files only)
    EXTRACTING --> INCOMPLETE: guaranty missing for a named guarantor (BR-101)
    EXTRACTING --> DATA_REVIEW: extraction and checks done
    DATA_REVIEW --> ACTIVE: all flags resolved and activated
    UPLOADED --> DECLINED: declined with a reason
    CLASSIFICATION_REVIEW --> DECLINED: declined with a reason
    INCOMPLETE --> DECLINED: declined with a reason
    DATA_REVIEW --> DECLINED: declined with a reason
    ACTIVE --> [*]
    DECLINED --> [*]
```

`CLASSIFICATION_REVIEW` is the pause US-02 needs ("confirm or change the document type before
extraction runs"); it does not appear in 03's diagram, which shows only the main path. Any
processing state can also show a failed document with a Retry action (NFR-08); the intake status
does not change on failure. `DECLINED` (Constitution I) is reachable from any non-processing state
before `ACTIVE` and needs a reason; it frees the queue package to be started again.

## Tables

### `intakes`

| Column | Type | Rules |
|---|---|---|
| `id` | uuid | |
| `status` | text | One of the lifecycle states above (check constraint) |
| `queue_key` | text null | Package key (`A` to `P`) when started from the queue; unique among intakes that are not `DECLINED` (partial unique index), so a package has at most one live intake |
| `created_by` | text | User ID, or `seed` |
| `created_at` | timestamptz | |
| `submitted_at` | timestamptz null | First submission; late files become available after it |
| `loan_id` | uuid null | Set on activation |
| `declined_by`, `declined_at`, `decline_reason` | text null, timestamptz null, text null | All set together; reason required (at least 3 characters) |
| `completeness` | jsonb | Latest report: `{required: [...], found: [...], missing: [{type, reason}]}` |

### `documents`

| Column | Type | Rules |
|---|---|---|
| `id` | uuid | |
| `intake_id` | uuid | FK |
| `loan_id` | uuid null | Set on activation |
| `filename` | text | |
| `size_bytes` | integer | 1 to 26,214,400 (25 MB) |
| `sha256` | char(64) | Unique per intake (FR-102) |
| `storage_key` | text | Document store key |
| `page_count` | integer | |
| `doc_type` | text null | Section 10.1 code |
| `doc_type_confidence` | numeric(4,3) null | 0 to 1 |
| `doc_type_confirmed_by` | text null | Set when a person confirms or changes the type |
| `state` | text | `PENDING`, `CLASSIFIED`, `EXTRACTED`, `SKIPPED` (`OTHER`), `FAILED` |
| `failure_reason` | text null | |
| `late_arrival` | boolean | True for files added through FR-114 |
| `added_by`, `added_at` | text, timestamptz | |

### `extracted_fields`

| Column | Type | Rules |
|---|---|---|
| `id` | uuid | |
| `intake_id`, `document_id` | uuid | FK |
| `doc_type` | text | Copied for convenience |
| `key`, `label`, `value_type` | text | From the section 10.2 field list (`text`, `date`, `money`, `pct`, `int`, `bool`) |
| `value` | text | Current value, as a string (money as a decimal string) |
| `original_value` | text | The extracted value; never changes (FR-108) |
| `confidence` | numeric(4,3) | 0 to 1 |
| `page` | integer | 1-based |
| `source_text` | text | |
| `source_found` | boolean | Result of the R3 check |
| `highlight` | jsonb null | Boxes for the source text on its page, found once at extraction (research R6) |
| `corrected_by`, `corrected_at` | text null, timestamptz null | |

Unique on (`document_id`, `key`).

### `flags`

| Column | Type | Rules |
|---|---|---|
| `id` | uuid | |
| `intake_id` | uuid | FK |
| `code` | text | See research R7 |
| `rule` | text | `BR-102`, `BR-103(a)` … `BR-103(g)`, `BR-104`, `R3` |
| `message` | text | Plain sentence shown to the analyst |
| `primary_field_id` | uuid null | The field the flag is shown on |
| `related_field_ids` | uuid[] | Other fields involved |
| `document_id` | uuid null | For document-level flags |
| `status` | text | `OPEN`, `RESOLVED` |
| `resolution` | text null | `CONFIRMED`, `CORRECTED`, `ACCEPTED` |
| `reason` | text null | Required for `ACCEPTED` |
| `resolved_by`, `resolved_at` | text null, timestamptz null | |

A check constraint forbids `resolution` in (`CONFIRMED`, `ACCEPTED`) when `code = 'UNSUPPORTED'`.
Activation requires zero `OPEN` flags (checked in the service and inside the activation
transaction).

### `loans`

| Column | Type | Rules |
|---|---|---|
| `id` | uuid | |
| `loan_number` | text | Unique (FR-111) |
| `borrower_legal_name` | text | |
| `status` | text | `ACTIVE` in F1 |
| `principal` | numeric(18,2) | |
| `annual_rate` | numeric(9,6) | Percent, for example `6.500000` |
| `terms` | jsonb | Validated `NoteTerms` (all note fields, decimals as strings) |
| `agreement` | jsonb | Loan agreement fields |
| `rm_user_id` | text null | Matched from `rm_name` to a seed user |
| `funding_date` | date null | From the closing statement, else the note date |
| `ledger_linked` | boolean | Whether the ledger had the loan number |
| `intake_id` | uuid | Unique |
| `activated_by`, `activated_at` | text, timestamptz | |
| `stage_evaluation` | text | `PENDING` in F1; F3 sets it |

The schedule is not stored. It is computed from `terms` by BR-201 on read (03 section 8).

### `contacts`

| Column | Type | Rules |
|---|---|---|
| `id` | uuid | |
| `loan_id` | uuid | FK |
| `role` | text | `BORROWER_PRIMARY`, `BORROWER_SECONDARY`, `SIGNER`, `GUARANTOR`, `NOTICE_BORROWER`, `NOTICE_LENDER`, `INSURANCE_AGENT`, `BANK_RM` |
| `name`, `organisation`, `title`, `email`, `phone`, `address` | text null | |
| `source_field_ids` | uuid[] | The fields the contact was built from |

Contacts built on activation: primary and secondary contact (application), signer (note
signatories), notice borrower (agreement), notice lender (agreement), each guarantor (guaranty),
insurance agent (certificate), bank RM (application `rm_name`, linked to the seed user).

### `audit_events`

| Column | Type | Rules |
|---|---|---|
| `id` | bigserial | Ordering key |
| `occurred_at` | timestamptz | |
| `actor_type` | text | `USER`, `AGENT`, `SYSTEM` |
| `actor_id` | text | User ID, agent ID (`AG-01`, `AG-02`), or `seed` / `system` |
| `action` | text | For example `INTAKE_STARTED`, `INTAKE_DECLINED`, `DOCUMENT_UPLOADED`, `DOCUMENT_CLASSIFIED`, `FIELDS_EXTRACTED`, `CHECKS_RUN`, `FLAG_RESOLVED`, `FIELD_CORRECTED`, `LATE_FILES_ADDED`, `LOAN_ACTIVATED`, `AS_OF_CHANGED` |
| `intake_id`, `loan_id` | uuid null | |
| `entity`, `entity_id` | text | |
| `before`, `after` | jsonb null | Input and output references or values |
| `model_id`, `model_version`, `prompt_version` | text null | Agent events only (Constitution IV). Live mode: the model ID from `ARIAL_MODEL` and the version the API reports. Recorded mode: `recorded` for both, because the recordings carry no model metadata, plus the recording path in `after` |
| `request_id` | text null | |

A trigger raises on `UPDATE` and `DELETE`; the repository has insert and select only. On
activation, the intake's events are linked to the loan by `intake_id`, so the loan timeline is
"events where `loan_id` = loan or `intake_id` = the loan's intake", ordered by `id`.

### `idempotency_keys`

(`user_id`, `key`) primary key, `method`, `path`, `request_hash`, `status_code`, `response_body`,
`created_at`. Rows older than 24 hours are ignored and pruned on write.

### `system_settings`

One row: `as_of_date` (date null), `updated_by`, `updated_at`.

## Domain value objects (no database)

- `NoteTerms`: loan number, borrower, principal, annual rate, rate type, day count, payment
  frequency, stated installment, first payment date, payment day, installments (N), amortization
  months (A), maturity date, balloon, late charge percent, grace days, default rate increment.
- `ScheduledInstallment`: number, due date, opening balance, payment, interest, principal, closing
  balance, interest percent, principal percent (BR-201).
- `Flag`: code, rule, message, primary field key, related field keys.
- `CompletenessReport`: required, found, missing (with reasons such as "Loan agreement names
  Okafor Family Holdings LLC as guarantor. No guaranty found.").
