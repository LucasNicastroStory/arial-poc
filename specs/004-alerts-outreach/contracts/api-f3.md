# API contract: F3 (under `/api/v1`)

| Method | Path | Roles | Requirement |
|---|---|---|---|
| GET | `/alerts` | rm, collections (their role's alerts) | FR-305 |
| GET | `/loans/{id}/alerts` | all | US-15 |
| POST | `/alerts/evaluate` | all | FR-303 |
| POST | `/alerts/{id}/snooze` | rm, collections; owner role only | FR-310 |
| POST | `/alerts/{id}/dismiss` | rm, collections; owner role only | FR-310 |
| POST | `/loans/{id}/outreach/drafts` | rm, collections | FR-306 |
| GET, PATCH | `/outreach/{id}` | rm, collections | BR-305 |
| POST | `/outreach/{id}/send` | rm, collections | FR-307, FR-311 |
| POST | `/loans/{id}/calls` | rm, collections | FR-309 |
| GET | `/loans/{id}/communications` | all | FR-308 |
| GET | `/loans/{id}/timeline` | all | US-14 |

`docs/openapi.json` is authoritative. New permission actions: `WORK_QUEUE`, `ALERT_ACT`,
`OUTREACH`, `ALERT_EVALUATE`.
