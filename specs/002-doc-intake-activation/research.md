# Research: F1 Document Intake and Loan Activation

Phase 0 decisions. Each one names what was chosen, why, and what else was considered.

## R1. Finding recorded agent outputs

- **Decision**: `RecordedLLM` builds an index at start-up by hashing every PDF in `seed/pdf/<key>/`
  and pairing it with `seed/llm-recordings/<key>/<DOC_TYPE>.json` through the recording's
  `file.filename`. A call is looked up by (prompt version, SHA-256 of the input file). A miss raises
  `NoRecording`, which the intake shows as "No recorded output for this file in recorded mode".
- **Rationale**: Matches 03 section 6 ("keyed by prompt version and input hash") while working with
  the F0 PDFs, whose bytes differ from the files the recordings were made from.
- **Alternatives**: Rewrite the hashes in the recordings (breaks the `seed-sync` check); match by
  filename only (an uploaded file with the same name but different content would get the wrong
  answer).

## R2. Live model mode

- **Decision**: A `GeminiLLM` adapter calls Gemini on Vertex AI through `google-genai` with the PDF
  bytes inline, temperature 0, and the agent's response schema. The model ID comes from
  `ARIAL_MODEL`. Live mode is chosen by `ARIAL_LLM_MODE=live` and refuses to start without
  credentials. Output that fails schema validation is retried once, then the step fails visibly
  (03 section 6, rule 1). Recorded ADR-011.
- **Rationale**: One structured call per document; smallest dependency that supports PDF input.
- **Alternatives**: ADK `LlmAgent` (larger dependency tree, no added behaviour for these agents).
- **Limit**: Cannot be verified here without Google Cloud credentials. Tests cover the adapter with
  a fake HTTP transport; a manual rehearsal step is in quickstart.md.

## R3. Verifying source text

- **Decision**: After extraction, each field's `source_text` is located on its `page` with the same
  normalization as the F0 generator (whitespace and end-of-line hyphens). If it is not found, the
  field gets a `SOURCE_NOT_FOUND` flag (treated like low confidence; can be confirmed or corrected).
- **Rationale**: Constitution IV requires every value to carry its source; this proves it does, and
  gives the highlight its location. In recorded mode it always passes (F0 verified all 94 files).
- **Alternatives**: Trust the agent's page and text (a live model can be wrong about either).

## R4. Running classification and extraction

- **Decision**: `submit` validates, sets `CLASSIFYING`, commits, and schedules processing as a
  background task in the API process. Each document's state (`PENDING`, `CLASSIFIED`, `EXTRACTED`,
  `FAILED`) is saved as it changes; the web app polls the intake every second while it is
  processing. `POST /intakes/{id}/retry` reruns failed steps only (NFR-08). An intake left in a
  processing state after a restart shows a Retry action.
- **Rationale**: Gives per-document progress (US-01) with no extra services. Recorded mode finishes
  in under a second; live mode in minutes.
- **Alternatives**: A task queue such as Celery or RQ (another service to run for a 16-package POC).

## R5. Document storage

- **Decision**: `LocalDocumentStore` on a named volume mounted at `/data/documents`, content-addressed
  by SHA-256 (`<sha[0:2]>/<sha>.pdf`), with rendered page images cached beside it. Starting a queue
  package copies its files from `seed/pdf/` into the store. `make reset` removes the volume.
- **Rationale**: Content addressing makes duplicate detection (FR-102) and idempotent re-upload
  natural. 03 names this adapter.

## R6. Page images and highlights

- **Decision**: `GET /documents/{id}/pages/{n}` returns a PNG rendered with pypdfium2 at 1.5x and
  cached. Field responses include `highlight: {page, width, height, boxes: [{x0, top, x1, bottom}]}`
  in PDF points, found with pdfplumber word positions for the source text. The web app scales the
  boxes over the image.
- **Rationale**: Uses the ADR-010 libraries; highlight logic is in Python and unit-tested.
- **Alternatives**: pdf.js in the browser (large dependency, text search in untested UI code).

## R7. Flags

- **Decision**: One row per flag: code, message, primary field, related fields, status (`OPEN`,
  `RESOLVED`), resolution (`CONFIRMED`, `CORRECTED`, `ACCEPTED`), reason, resolver, time. Checks
  re-run after every correction; a flag whose condition no longer holds closes as `CORRECTED`, and a
  new failure opens a new flag. The primary field follows 04's expected items: BR-103(b) on the
  agreement's loan amount, (c) on the note's stated installment, (d) on the note's maturity date,
  (f) on the insured name, (a) and (g) on the non-note or non-application value, BR-102 and BR-104
  on the field itself. `UNSUPPORTED` cannot be confirmed or accepted.
- **Codes**: `LOW_CONFIDENCE`, `SOURCE_NOT_FOUND`, `INVALID_VALUE` (a typed value that cannot be read, such as a principal that is not an amount), `BORROWER_NAME_MISMATCH`, `AMOUNT_MISMATCH`,
  `INSTALLMENT_MISMATCH`, `MATURITY_MISMATCH`, `GUARANTOR_MISMATCH`, `INSURED_NAME_MISMATCH`,
  `TAX_ID_MISMATCH`, `UNSUPPORTED`. Document-level: `LOW_CLASSIFICATION_CONFIDENCE`,
  `DUPLICATE_REQUIRED_TYPE`.

## R8. Acting user, permissions and errors

- **Decision**: In demo mode the web app sends `X-User-Id`; a `current_user` dependency loads the
  user or returns 401. `require(Action)` checks one table (`application/permissions.py`, mirrored in
  `contracts/permissions.md`) and returns 403. With demo mode off there is no sign-in in the POC, so
  every user-scoped route returns 401 (production SSO is `[LATER]`). Errors use RFC 9457
  `application/problem+json` with a stable `type` per error.
- **Rationale**: 03 sections 9 and 12; one table is easy to test per role.

## R9. Typed client

- **Decision**: `make docs` exports `docs/openapi.json`; `pnpm gen:api` runs `openapi-typescript` to
  write `frontend/src/api/schema.d.ts`, committed. CI fails if either is stale.
- **Rationale**: 05 section 2 ("typed client generated from OpenAPI"); one source of truth.

## R10. Idempotency

- **Decision**: State-changing POST and PATCH routes accept `Idempotency-Key`. A table stores
  (user, key, method, path, request hash, status, body) for 24 hours; a repeat with the same request
  returns the stored response, with a different request returns 409. Activation is also protected
  by the unique loan number and a row lock on the intake.
- **Rationale**: 03 section 9 and Constitution VIII.

## R11. As-of date

- **Decision**: A one-row `system_settings` table holds the demo as-of date. `SettingsClock`
  returns it, or `ARIAL_AS_OF_DATE` when unset. `PUT /system/as-of` (demo mode only, any role)
  stores it and audits the change. Reset drops the database, restoring the default.
- **Rationale**: Shared setting (clarification); Constitution III.

## R12. Seeding through the pipeline

- **Decision**: `python -m arial.seed` loads users, then for each package with `seeded: true`, in key
  order, skips it if its loan number exists, otherwise runs start → submit → (late files, if any) →
  resolve every open flag as actor `seed` (confirm, reason "Seed data") → activate. Runs
  synchronously in the entrypoint with `RecordedLLM` regardless of `ARIAL_LLM_MODE`.
- **Rationale**: 04 section 5; one pipeline, full audit history for every seeded loan.
- **Note**: The prototype run found no flags on the ten seeded packages, so no seeded loan needs a
  resolution today; the step stays for future data.
