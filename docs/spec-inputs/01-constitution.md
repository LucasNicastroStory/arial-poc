# ARIAL Constitution

These principles govern the whole ARIAL build. Every specification, plan, task, and line of code must follow them. When a requirement conflicts with a principle, the principle takes priority.

Version 2.0.0. Supersedes 1.0.0. The scope changed from "intake to Loan IQ booking" to "PDF intake to loan servicing workspace".

---

## Article 1: People decide and agents prepare

1. Agents read, extract, summarise, and draft. People make decisions and take actions.
2. ARIAL MUST NOT send any communication, change a loan's stage, initiate a default, or change loan data unless a named user has explicitly acted.
3. Initiating a default MUST follow maker-checker. The person who approves must be a different user from the person who initiated, and must hold the Credit Officer role.
4. Every human decision point MUST offer a way to decline or send back, and declining MUST require a reason.

## Article 2: Every number is computed deterministically

1. Amounts, rates, dates, days past due, schedules, fees, payoff estimates, journey stages, and alerts MUST be calculated by deterministic code. A language model never calculates them.
2. Money MUST be represented as exact decimals and never as binary floating point, whether in Python, the database, the API, or the browser.
3. Every rounding rule MUST be written down in the requirements and implemented in exactly one place.
4. Any figure shown in the interface MUST be reproducible from the stored inputs and the as-of date.

## Article 3: Time is an input

1. Domain logic MUST NOT read the system clock. The current date reaches it through a clock interface as an explicit as-of date.
2. Given the same as-of date and the same data, ARIAL MUST produce the same stages, alerts, and figures.
3. Financial dates are calendar dates with no time component. Event timestamps are stored in UTC.

## Article 4: Everything can be traced

1. Every extracted value MUST carry its source: document, page, and the text it was read from.
2. Every agent run, user action, alert change, stage change, and outbound communication MUST be written to an append-only audit log. Each entry records the actor, a timestamp, and references to the input and the output.
3. Every agent output MUST record the model name, the model version, and the prompt version.
4. Application code never updates or deletes audit records.

## Article 5: Uncertainty is shown, not hidden

1. Every extracted field MUST carry a confidence score between 0 and 1.
2. A value below its confidence threshold, or a value that fails a consistency check, MUST go to a person. ARIAL never accepts it silently, fills it with a default, or guesses.
3. A loan MUST NOT become active until every flagged field has been resolved by a person.
4. A loan term ARIAL cannot model (for example a variable rate in the POC) MUST be flagged as unsupported rather than approximated.

## Article 6: Generated text is checked against facts

1. Text an agent drafts for a borrower MUST be grounded in a facts payload that deterministic code has assembled.
2. Before a message can be sent, every amount and date it contains MUST match a value in its facts payload. Any mismatch MUST be shown to the user and resolved first.
3. Legal notices, such as a notice of default, MUST be produced from fixed templates. A language model never writes them freely.

## Article 7: Synthetic data and safe outputs only

1. The POC MUST use only synthetic borrowers, documents, contacts, and payment data.
2. No real customer data may be committed to the repository, uploaded, or sent to a model.
3. Outbound email MUST go only to a local mail catcher. The application MUST refuse to start in demo or development mode if its mail host is not local.
4. All synthetic email domains MUST use the reserved `.example` domain.

## Article 8: Integration goes through ports

1. Every external dependency is reached only through an interface: the servicing ledger, outbound mail, document storage, the language model, and the clock.
2. Replacing a mock with a real implementation MUST NOT require changes to domain code or agent code.
3. Actions that write MUST be idempotent. Repeating the same action MUST NOT create a duplicate effect.

## Article 9: Least privilege

1. Each agent can use only the tools and data its step needs. No agent has a tool that sends mail or changes loan state.
2. Users see only the actions their role permits. The API enforces those permissions independently of the interface.
3. Secrets never appear in code, prompts, logs, or the repository.

## Article 10: The repository is the deliverable

1. All code, specifications, seed data, and documentation live in a single GitHub repository, which is handed over with the demo.
2. A clean checkout MUST run the demo with one documented command.
3. Every change reaches `main` through a pull request that passes CI.
4. Architecture decisions are recorded as ADRs in `docs/adr/`.
5. Engineering standards in `05-repository-and-engineering-standards.md` are binding.

## Article 11: Tested behaviour

1. Every requirement tagged `[POC]` MUST have at least one automated test.
2. The domain engine (schedules, delinquency, fees, payoff, stages, alerts) MUST be tested against the expected values in `04-poc-scope-and-demo-data.md` and the schedule fixtures in `fixtures/`.
3. Tests MUST NOT call a live model. Recorded agent outputs are used in their place.
4. The demo script MUST have an automated end-to-end test.

## Article 12: Build for the demo and design for production

1. Build the smallest slice that shows the full flow from PDFs to loan workspace to action.
2. `[POC]` items are built. `[STRETCH]` items are built only after the POC definition of done is met. `[LATER]` items are never built.
3. Prefer one clear implementation over a configurable abstraction. Add an interface only where this pack names one.

## Governance

- Changing this constitution requires a written rationale and a version bump.
- Ratified 2026-12-09.
