# Data Model: F0 Repository Foundation

F0 creates one database table and defines the shape of the seed files that later features read.
Later features add tables through new migrations; F0's migration is the baseline.

## Database

### `users` (migration `0001_users`)

| Column | Type | Rules |
|---|---|---|
| `id` | `text` primary key | Matches `seed/users.json` ids, for example `u-ops-01` |
| `name` | `text` not null | |
| `role` | `text` not null | One of `ops_analyst`, `rm`, `collections`, `credit_officer`, `auditor` (check constraint) |
| `email` | `text` not null unique | Must end in `.example` (check constraint) |
| `phone` | `text` null | |

Seeding upserts by `id`, so running it twice changes nothing (FR-006). The `system` actor used for
seed audit entries arrives with the audit log in F1.

## Seed files (read-only inputs)

Copied from `docs/spec-inputs/fixtures/` by `tools/sync_seed.py`. Their schemas are in
[contracts/](./contracts/). Where prose in the spec pack and these files differ, the files win.

### Seed loan definition: `seed/loans/<key>.json`

| Field | Meaning |
|---|---|
| `key` | `A` to `P` |
| `loanNumber` | For example `4100-0117` |
| `borrower` | Borrower legal name |
| `seeded` | `true` for the ten portfolio loans, `false` for intake-queue packages |
| `queue` | `null`, or `{received, from, note}` for queue packages |
| `documents` | Map of document type to `{field_key: value}` as printed in the PDF |
| `heldBackDocuments` | Document types that arrive after the rest of the package |
| `forcedConfidence` | Planted low-confidence fields, for example `{"PROMISSORY_NOTE.grace_days": 0.84}` |

Values are strings. Money is a decimal string with two places, percentages are strings such as
`"7.25"`, dates are ISO `YYYY-MM-DD`.

### Recorded agent output: `seed/llm-recordings/<key>/<DOC_TYPE>.json`

| Field | Meaning |
|---|---|
| `file` | `{filename, bytes, sha256}` of the package file as recorded |
| `ag01_classification` | `{prompt_version, doc_type, confidence, rationale}` |
| `ag02_extraction.fields[]` | `{key, label, type, value, confidence, page, source_text}` |

The generator must print each `source_text` on `page` exactly (FR-008).

### Ledger: `seed/ledger/<loan_number>.json`

Array of `{id, loanNumber, effectiveDate, type, amount, installment}` with `type` in
`INSTALLMENT_PAYMENT` or `LATE_CHARGE_PAYMENT` (02 section 10.3).

### Users, lender, activity, default cases

`seed/users.json` (five users), `seed/lender.json` (name, notice address, email),
`seed/activity.json` and `seed/default_cases.json` (used from F3 and F4).

## Generated document package: `seed/pdf/<key>/<filename>.pdf`

One PDF per entry in `documents`, file name from the recorded output's `file.filename`. Page count
follows 04 section 7. Every page ends with "SYNTHETIC DATA. FOR DEMONSTRATION ONLY."

## Component health (API response, not stored)

`{status, components: {database, mail}, version, as_of}`. Each component is `up` or `down`. See
[contracts/api-f0.openapi.yaml](./contracts/api-f0.openapi.yaml).
