# Permissions added in F2

| Action | Meaning | Ops | RM | Collections | Credit officer | Auditor |
|---|---|---|---|---|---|---|
| `LOAN_READ` (F1) | portfolio, Loan 360, schedule, CSV, payments, payoff, brief, contacts, documents | Yes | Yes | Yes | Yes | Yes |
| `CONTACT_EDIT` (new) | add or edit a contact | Yes | Yes | Yes | | |

The route-to-action table in `application/permissions.py` stays the single source; the integration
test checks every route for every role.
