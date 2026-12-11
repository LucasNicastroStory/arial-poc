# Data Model: F3

Migration `0004_alerts`.

## alerts
One row per (rule, loan, anchor), ever (unique). Columns: severity, owner_role, status (`OPEN`,
`SNOOZED`, `ACTIONED`, `DISMISSED`, `SUPERSEDED`, `RESOLVED`), due_on, reason, figures (jsonb),
opened_on and closed_on (business dates), snoozed_until, status_reason, actioned_by, outreach_id,
communication_id, created_at, updated_at.

## communications
channel (`EMAIL`, `CALL`), occurred_on (business date), by_user, contact_id, to_address (must end
in `.example`), cc, subject, body, outcome (`REACHED`, `LEFT_VOICEMAIL`, `NO_ANSWER`,
`PROMISE_TO_PAY`, `DISPUTE`), notes, promise_date and promise_amount (both required for a
promise to pay), alert_id, message_id.

## outreach
loan_id, alert_id, contact_id, status (`DRAFT`, `SENT`), subject, body, facts (the payload it was
drafted from), confirmed (values the sender confirmed), model_id, model_version, prompt_version,
created_by, sent_at, communication_id.

## loans
+ activated_on (date).
