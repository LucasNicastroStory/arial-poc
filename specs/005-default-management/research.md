# Research: F4 Default Management

## R1 Notice date and figures
- **Decision**: the notice is dated on the approval date and its figures are computed as of that date. Before approval the preview uses the current as-of date and is marked as a draft.
- **Rationale**: BR-404 requires the amounts as of the notice date; 04 section 6.2 gives the values on approval on 15 Dec 2026.

## R2 Evidence at initiation and now
- **Decision**: the evidence is stored as JSON with the case at initiation. The case page shows the current figures (or the approval-date figures once approved) and notes the initiation figures when they differ.
- **Rationale**: US-20 asks for "the same evidence the initiator saw"; the approver should also see if anything has changed since.

## R3 Where the notice lives
- **Decision**: a `documents` row with type `NOTICE_OF_DEFAULT`, no intake, `added_by` the approver, file in the document store. It opens and downloads like any other loan document.
- **Rationale**: FR-406 says the loan's documents. Making `intake_id` nullable is the smallest change.

## R4 Rendering
- **Decision**: Jinja2 HTML template rendered with WeasyPrint, behind a `NoticeRenderer` port. The footer is a CSS running footer (`@page` margin box), so it repeats on every page.
- **Rationale**: both libraries are already in the image for the F0 document generator; a port keeps the service testable.

## R5 Alerts after approval
- **Decision**: `case_state == APPROVED` suppresses AL-03 to AL-06 and AL-09 in the pure rules; approval re-evaluates the loan with those rules marked `SUPERSEDED` rather than `RESOLVED`. AL-10 is anchored on the case id, due two days after approval, and is actioned by "mark notice sent".
- **Rationale**: BR-405 and 04 section 6.2 ("AL-06 becomes SUPERSEDED, AL-10 opens with a due date of 2026-12-17").

## R6 Idempotency
- **Decision**: every POST takes an idempotency key (replayed response). In addition the service treats a transition to the state the case is already in as a no-op, and refuses a conflicting one with 409 (BR-403).

## R7 Notice methods
- **Decision**: Certified mail, Courier, Hand delivery, Email and certified mail. The sent date must be on or after the approval date and not after the as-of date.
- **Rationale**: the spec pack names certified mail only; the others are common for commercial notices and keep the field structured.
