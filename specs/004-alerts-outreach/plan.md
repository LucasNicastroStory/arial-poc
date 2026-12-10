# Implementation Plan: F3 Journey Stages, Alerts and Outreach

**Branch**: `004-alerts-outreach` | **Date**: 2026-12-10 | **Spec**: [spec.md](./spec.md)

## Summary

- `domain/alerts.py` (pure): the ten rules of BR-302 evaluated as of D from the F2 snapshot, the
  stage, insurance expiry, promises to pay and default cases; returns alert hits with rule,
  anchor, severity, owner, due date, reason text and figures. Golden-tested against the fixture
  for all sixteen loans.
- `application/alert_service.py`: reconciles hits with stored alerts (create, reopen, supersede,
  resolve, unsnooze) per BR-303, audits every change as `system`, and runs on activation, on
  as-of change, at seed time and on request. Snooze and dismiss with BR-304 limits.
- `application/outreach_service.py`: facts payload (F2 brief facts plus the alert's figures and
  the recipient), AG-04 drafting through the `Writer` port, BR-305 fact check with highlighted
  unmatched values and audited confirmations, send through the `Mailer` port, communication log,
  alert `ACTIONED`. Calls and promises to pay.
- Timeline: stage periods from `stage_history` plus funding, first payment, late payments,
  communications and default case events.
- Web: My Work page, alerts on Loan 360 with Reach out, Log call, Snooze, Dismiss; outreach
  composer with live fact check; Timeline tab; last contact; portfolio alert counts.

## Technical Context

No new dependencies. Migration `0004_alerts`: `alerts`, `communications`, `outreach`,
`loans.activated_on`. Mail through the existing SMTP adapter to Mailpit.

## Constitution Check

| Principle | How F3 complies | Status |
|---|---|---|
| I. People decide, agents prepare | AG-04 only drafts; a person edits, confirms and sends. Alerts recommend; people act | Pass |
| II. Deterministic numbers | Alert rules are pure functions of the snapshot and D | Pass |
| III. Time is an input | Alerts are evaluated as of D; time travel opens and closes them | Pass |
| IV. Everything is traceable | Every alert change, draft, confirmation, send and call is audited; outreach links to its alert | Pass |
| V. Uncertainty is surfaced | Unmatched values are highlighted and block send | Pass |
| VI. Generated text is checked against facts | BR-305 on every draft and again at send | Pass |
| VII. Synthetic data and safe outputs | Recipients must be `.example` loan contacts; SMTP only to the local catcher | Pass |
| VIII. Integration through ports | Mailer, Writer, Clock, Ledger | Pass |
| IX. Least privilege | Work queue, outreach and calls for RM and collections; snooze and dismiss only for the owner role | Pass |
