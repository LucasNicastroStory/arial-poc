# Research: F2 Loan 360 Workspace

## R1 Where the journey stage is computed

- **Decision**: F2 computes the stage as of D and the stage history in the domain (`stage.py`). F3 displays the history and drives alerts from it.
- **Rationale**: demo steps 1 and 7 are F2 checkpoints and need the stage. The stage depends only on F2 figures plus default case dates. The fixture includes the history, so it is proved now.
- **Alternatives**: leave the stage to F3 (portfolio would show no stage until F3, failing step 1).

## R2 Default cases before F4

- **Decision**: migration `0003` creates `default_cases` with the columns F4 needs. F2 seeds Loan H (pending since 2026-12-11) and Loan I (approved 2026-08-05, notice sent 2026-08-06) from `seed/default_cases.json` and only reads them.
- **Rationale**: the stage rule needs them; creating the table once avoids a second migration of the same table.

## R3 Schedule chart

- **Decision**: a hand-written SVG component: stacked bars (interest, principal) per installment on one axis and the remaining balance as a line on a second axis. Balloon bar is labelled. Table view remains the accessible equivalent.
- **Rationale**: one chart with up to 84 bars; a charting library would add weight and its own accessibility gaps. Colours from the existing palette; colour is never the only signal (legend and labels).
- **Alternatives**: Recharts or similar (extra dependency, harder to control contrast).

## R4 Loan brief in recorded mode

- **Decision**: a `BriefWriter` port with two adapters. `TemplateBriefWriter` (recorded mode, model id `template`, prompt version `ag03-brief-v1`) composes 5 to 8 points from the facts payload. `GeminiBriefWriter` (live mode) sends the facts payload to the model with prompt `ag03-brief-v1` and validates the `LoanBrief` schema, retrying once.
- **Rationale**: recorded outputs cannot exist for every as-of date and every state of the data. The template writer is deterministic, needs no network and uses only facts, so the demo is repeatable.
- **Fact check**: every currency amount and every date in a point, after normalising formats, must equal a value in the facts payload; a point that fails is dropped and the drop is recorded in the audit event. Applies to both writers.
- **Cache**: `loan_briefs` keyed by loan and the SHA-256 of the canonical facts payload. A cache hit returns the stored brief without an audit event.

## R5 Contact edits

- **Decision**: contacts gain `origin` (`EXTRACTED` or `USER`), `original` (the extracted values, written on the first edit and never changed), `updated_by` and `updated_at`. Edits and additions write `CONTACT_UPDATED` / `CONTACT_ADDED` audit events with before and after.
- **Validation**: email must end in `.example` (Constitution VII); role must be a known contact role; name or organisation required.

## R6 Ledger data issues

- **Decision**: the snapshot carries data issues (overpayment, unknown installment, excess late-charge payment). Loan 360 shows them under a "Data issues" notice. None occur in the seed ledger.

## R7 Next installment and days since due

- **Decision**: next installment is the first with a due date on or after D, none when the loan is paid off. Days since due counts from the most recent due date on or before D, or from the funding date when none has fallen due. Both match all sixteen fixture values.
