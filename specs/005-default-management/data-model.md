# Data Model: F4

Migration `0005_default`.

## default_cases
Existing table (F2) with status (`PENDING_APPROVAL`, `APPROVED`, `REJECTED`, `WITHDRAWN`), reason,
initiated_by and initiated_on, decided_by and decided_on, decision_reason, notice_sent_on,
notice_method. F4 adds:

- `evidence` (jsonb): the evidence at initiation: as_of, stage, dpd, past-due lines (number, due
  date, amount), installments amount, late charges, total, cure days, default rate, borrower
  notice party, guarantors.
- `notice_document_id`: the stored notice PDF, set on approval.

At most one `PENDING_APPROVAL` or `APPROVED` case per loan (BR-401, checked in the service).

## documents
- `intake_id` is nullable: generated notices belong to the loan, not an intake.
- `doc_type` may be `NOTICE_OF_DEFAULT`.

## Audit actions
`DEFAULT_INITIATED`, `DEFAULT_WITHDRAWN`, `DEFAULT_APPROVED` (with the notice document id),
`DEFAULT_REJECTED`, `NOTICE_MARKED_SENT`, and the alert changes from re-evaluation.
