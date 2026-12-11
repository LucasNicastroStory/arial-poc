# Research: F3 Journey Stages, Alerts and Outreach

## R1 Stage history is derived, not stored
- **Decision**: `stage_history` (F2 domain) replays BR-301 event dates on read. No table.
- **Rationale**: the inputs (terms, ledger, default cases, D) fully determine it; a stored copy could drift. Proved against all sixteen fixture histories.

## R2 Reconciling alerts
- **Decision**: `evaluate` (pure) returns what fires as of D. The service creates missing keys, updates the reason and figures on live alerts, supersedes lower delinquency alerts when a higher one fires, resolves live alerts that no longer fire, reopens alerts the system closed if they fire again, and ends snoozes whose date has come.
- **Rationale**: BR-303 forbids duplicates; reopening by key keeps that while letting the demo move the as-of date backwards. People's decisions (`ACTIONED`, `DISMISSED`) are never reopened.

## R3 AL-01 activation date
- **Decision**: `loans.activated_on` stores the as-of date at activation; seeded loans get the seed-time as-of date.
- **Rationale**: the fixture's AL-01 due dates (20 Dec 2026 for D and L) are activation on 15 Dec 2026 plus five days.

## R4 Outreach in recorded mode
- **Decision**: AG-04 uses the same `Writer` port as AG-03. The template writer has one template per rule, built only from the facts payload; live mode uses prompt `ag04-outreach-v1`.
- **Fact check**: amounts (with or without `$` and grouping) and dates (ISO, "1 Dec 2026", "December 1, 2026") are found with their positions, compared to every value in the facts payload, and returned with subject or body offsets so the web app can mark them. Confirmations are stored per draft and audited; a confirmation only counts while that exact value is still in the text.

## R5 Calls action alerts
- **Decision**: a call logged against an alert actions it when the outcome is `REACHED`, `PROMISE_TO_PAY` or `DISPUTE`; `NO_ANSWER` and `LEFT_VOICEMAIL` leave it open.

## R6 Mail
- **Decision**: the existing `Mailer` port and SMTP adapter, which refuses non-local hosts outside production. The message ID is the outreach ID, so a repeated send is a no-op.
