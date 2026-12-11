# API contract: F2 (under `/api/v1`)

The generated `docs/openapi.json` is the authoritative schema; CI fails if it is stale. Errors are
RFC 9457 problem details. Every request names the acting user in `X-User-Id`.

| Method | Path | Returns | Roles | Requirement |
|---|---|---|---|---|
| GET | `/loans?stage=&rm=&has_alerts=&sort=&order=` | Portfolio rows: id, loan number, borrower, outstanding principal, stage, DPD, open alerts, next due date, RM | all | FR-201 |
| GET | `/loans/{id}` | Loan 360 snapshot: header, key figures, terms and panels with sources, data issues, ledger found | all | FR-202, FR-203, FR-211, FR-212 |
| GET | `/loans/{id}/schedule` | Applied schedule rows with status, paid date, days late, late charge; totals | all | FR-205 |
| GET | `/loans/{id}/schedule.csv` | Same rows as CSV | all | FR-207 |
| GET | `/loans/{id}/payments` | Ledger transactions with the installment applied to and any excess; late summary; past due split | all | FR-208 |
| GET | `/loans/{id}/payoff` | Payoff components and total, with the estimate label | all | FR-209 |
| GET | `/loans/{id}/brief` | Points with sources, writer, prompt version, as-of | all | FR-210 |
| GET | `/loans/{id}/contacts` | Contacts with origin, original values and source documents | all | FR-204 |
| POST | `/loans/{id}/contacts` | Add a contact | ops_analyst, rm, collections | FR-204 |
| PATCH | `/loans/{id}/contacts/{contact_id}` | Edit a contact | ops_analyst, rm, collections | FR-204 |

Every computed response carries `as_of`.

Amounts are decimal strings with two places. Dates are ISO 8601.
