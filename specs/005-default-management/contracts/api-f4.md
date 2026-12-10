# API contract: F4 (under `/api/v1`)

| Method | Path | Roles | Requirement |
|---|---|---|---|
| GET | `/loans/{id}/default-cases/preview` | all | FR-401, FR-402, FR-403 |
| POST | `/loans/{id}/default-cases` | collections | FR-401, US-19 |
| GET | `/default-cases?status=` | all | US-20 (credit officer queue: `PENDING_APPROVAL`) |
| GET | `/default-cases/{id}` | all | US-20 |
| POST | `/default-cases/{id}/withdraw` | collections; the initiator only | US-19 |
| POST | `/default-cases/{id}/decision` | credit officer; never the initiator | FR-404, FR-405, FR-406, BR-402 |
| POST | `/default-cases/{id}/notice-sent` | collections | FR-407 |

Every POST accepts `Idempotency-Key` (FR-408). Refusals: 403 for the wrong role or the initiator
deciding, 409 when BR-401 or BR-403 does not allow the transition, 422 for a missing reason, an
unknown method or a date outside the allowed range. `docs/openapi.json` is authoritative. New
permission actions: `DEFAULT_INITIATE`, `DEFAULT_DECIDE`.
