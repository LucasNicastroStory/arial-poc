# ARIAL Constitution

ARIAL turns a commercial loan's origination PDFs into a loan servicing workspace with alerts and
actions. This constitution governs every specification, plan, task and line of code in this
repository. Where a requirement conflicts with a principle, the principle wins. Source:
`docs/spec-inputs/01-constitution.md` (spec pack v2.1).

## Core Principles

### I. People Decide, Agents Prepare

- Agents read, extract, summarise and draft. People make decisions and take actions.
- ARIAL MUST NOT send a communication, change a loan's stage, initiate a default or change loan
  data without an explicit action by a named user.
- Default initiation MUST be maker-checker: the approver MUST hold the Credit Officer role and
  MUST NOT be the initiator.
- Every human decision point MUST offer decline or send-back, and declining MUST require a reason.

Rationale: the client is a bank; accountability for credit and collections actions stays with
people.

### II. Deterministic Numbers

- Amounts, rates, dates, days past due, schedules, fees, payoff estimates, journey stages and alerts
  MUST be produced by deterministic code. A language model MUST NOT compute any of them.
- Money MUST be exact decimal in Python, the database, the API and the browser. Binary floating
  point MUST NOT be used for money.
- Each rounding rule MUST be specified in the requirements and implemented in exactly one place.
- Every displayed figure MUST be reproducible from stored inputs and the as-of date.

Rationale: a figure that cannot be reproduced cannot be defended to a credit committee or auditor.

### III. Time Is an Input

- Domain logic MUST NOT read the system clock. The current date reaches it through a clock port
  as an explicit as-of date.
- The same data and as-of date MUST produce the same stages, alerts and figures.
- Financial dates are calendar dates without time. Event timestamps are stored in UTC.

### IV. Everything Is Traceable

- Every extracted value MUST carry its source document, page and source text.
- Every agent run, user action, alert change, stage change and outbound communication MUST be
  written to an append-only audit log with actor, timestamp, input reference and output reference.
- Every agent output MUST record the model name, model version and prompt version.
- Application code MUST NOT update or delete audit records.

### V. Uncertainty Is Surfaced

- Every extracted field MUST carry a confidence score between 0 and 1.
- A value below its threshold, or failing a consistency check, MUST be routed to a person. It MUST
  NOT be silently accepted, defaulted or guessed.
- A loan MUST NOT become active until every flagged field has been resolved by a person.
- A loan term the POC cannot model, such as a variable rate, MUST be flagged as unsupported, not
  approximated.

### VI. Generated Text Is Checked Against Facts

- Borrower-facing text drafted by an agent MUST be grounded in a facts payload assembled by
  deterministic code.
- Every amount and date in a message MUST match a value in its facts payload before it can be
  sent. Mismatches MUST be shown to the user and resolved first.
- Legal notices, including the notice of default, MUST be produced from fixed templates and MUST
  NOT be free-written by a model.

### VII. Synthetic Data and Safe Outputs Only

- The POC MUST use synthetic borrowers, documents, contacts and payment data only. Real customer
  data MUST NOT be committed, uploaded or sent to a model.
- Outbound email MUST go only to a local mail catcher. The application MUST refuse to start in
  demo or development mode with a non-local mail host.
- Synthetic email addresses MUST use the reserved `.example` domain.

### VIII. Integration Through Ports

- Every external dependency (servicing ledger, intake queue, mail, document storage, language
  model, clock) MUST be reached only through a port.
- Replacing a mock adapter with a real one MUST NOT require changes to domain or agent code.
- Writing actions MUST be idempotent.

### IX. Least Privilege

- Each agent MUST have only the tools and data its step needs. No agent may hold a tool that sends
  mail or changes loan state.
- Users MUST see only the actions their role permits, and the API MUST enforce those permissions
  independently of the user interface.
- Secrets MUST NOT appear in code, prompts, logs or the repository.

## Delivery Scope

- Build the smallest slice that shows the full flow from PDFs to loan workspace to action.
- Items tagged `[POC]` are built. Items tagged `[STRETCH]` are built only after the POC definition
  of done (`docs/spec-inputs/04-poc-scope-and-demo-data.md` section 10) is met. Items tagged
  `[LATER]` are never built.
- Prefer one clear implementation over a configurable abstraction. Add an interface only where the
  spec pack names one.
- The expected values and fixtures in `docs/spec-inputs/fixtures/` are the acceptance oracle. Where
  prose and fixtures differ, the fixtures win.

## Development Workflow and Quality Gates

- All code, specifications, seed data and documentation live in this one GitHub repository, which
  is handed over with the demo.
- A clean checkout MUST start the demo with one documented command (`make demo`).
- Every change reaches `main` through a pull request that passes CI.
- Architecture decisions are recorded as ADRs in `docs/adr/`.
- `docs/spec-inputs/05-repository-and-engineering-standards.md` is binding.
- Every `[POC]` requirement MUST have at least one automated test. Domain logic MUST be tested
  against the fixtures. Tests MUST NOT call a live model. The demo script MUST have an automated
  end-to-end test.

## Governance

This constitution supersedes all other practices in this repository. Amendments require a written
rationale in the pull request, a version bump under semantic versioning (MAJOR for removed or
redefined principles, MINOR for added or expanded principles, PATCH for wording), and a matching
update to `docs/spec-inputs/01-constitution.md`. Every plan runs a Constitution Check against this
document, and every pull request review confirms compliance. Complexity that departs from a
principle MUST be justified in the plan's complexity tracking table.

**Version**: 2.0.0 | **Ratified**: 2026-12-09 | **Last Amended**: 2026-12-10
