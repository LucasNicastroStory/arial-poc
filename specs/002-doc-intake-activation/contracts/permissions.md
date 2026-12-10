# Permissions enforced by the API (FR-903)

From 02 section 11, for the actions that exist in F1. `application/permissions.py` holds this table
and an integration test calls every route as every role.

| Action | Routes | ops_analyst | rm | collections | credit_officer | auditor |
|---|---|---|---|---|---|---|
| `INTAKE_WRITE` | start from queue, create intake, upload, submit, retry, late files, confirm document type, resolve flag, correct field, activate | Yes | | | | |
| `INTAKE_READ` | queue, intake, fields, documents, page images | Yes | Yes | Yes | Yes | Yes |
| `LOAN_READ` | loan list, loan summary, schedule | Yes | Yes | Yes | Yes | Yes |
| `AUDIT_READ` | loan audit timeline and export | | | | Yes | Yes |
| `AS_OF_WRITE` | set the as-of date (demo mode only) | Yes | Yes | Yes | Yes | Yes |
| (any user) | current user, users list, as-of date, health | Yes | Yes | Yes | Yes | Yes |

The system actor `seed` is not a user and cannot call the API; seeding calls the application
services directly and is audited as `SYSTEM`/`seed`.

Responses: no or unknown `X-User-Id` → 401; known user without the action → 403; demo-only route
with demo mode off → 404.
