<!--
Sync Impact Report
- Version change: uninitialized template (supersedes 1.0.0 in spec pack) → 2.0.0
- Modified principles:
  - [PRINCIPLE_1_NAME] → Article 1: People decide and agents prepare (NON-NEGOTIABLE)
  - [PRINCIPLE_2_NAME] → Article 2: Every number is computed deterministically (NON-NEGOTIABLE)
  - [PRINCIPLE_3_NAME] → Article 3: Time is an input (NON-NEGOTIABLE)
  - [PRINCIPLE_4_NAME] → Article 4: Everything can be traced (NON-NEGOTIABLE)
  - [PRINCIPLE_5_NAME] → Article 5: Uncertainty is shown, not hidden (NON-NEGOTIABLE)
- Added sections:
  - Articles 6–12 under Core Principles (expanded from 5 template slots to all 12 ARIAL articles)
  - Scope & Authority (populates [SECTION_2_NAME])
  - Quality Gates & Delivery Workflow (populates [SECTION_3_NAME])
- Removed sections: None
- Bracketed tokens note: `[POC]`, `[STRETCH]`, and `[LATER]` are literal requirement priority tags from the ARIAL Spec Input Pack, not unfilled template placeholders.
- Follow-up TODOs: None
-->
# ARIAL Constitution

## Core Principles

### Article 1: People decide and agents prepare (NON-NEGOTIABLE)

1. Agents MUST only read, extract, summarise, and draft. People MUST make all decisions and take all actions.
2. ARIAL MUST NOT send any communication, change a loan's stage, initiate a default, or change loan data unless a named user has explicitly acted.
3. Initiating a default MUST follow maker-checker. The person who approves MUST be a different user from the person who initiated, and MUST hold the Credit Officer role.
4. Every human decision point MUST offer a way to decline or send back, and declining MUST require a reason.

**Rationale**: Preserves human accountability and dual-control governance over credit and servicing actions while restricting AI agents strictly to preparatory work.

### Article 2: Every number is computed deterministically (NON-NEGOTIABLE)

1. Amounts, rates, dates, days past due, schedules, fees, payoff estimates, journey stages, and alerts MUST be calculated by deterministic code. A language model MUST NOT calculate them.
2. Money MUST be represented as exact decimals and MUST NOT be represented as binary floating point, whether in Python, the database, the API, or the browser.
3. Every rounding rule MUST be written down in the requirements and MUST be implemented in exactly one place.
4. Any figure shown in the interface MUST be reproducible from the stored inputs and the as-of date.

**Rationale**: Eliminates probabilistic hallucination and binary floating-point drift from financial calculations so every displayed monetary value and schedule is exact and reproducible.

### Article 3: Time is an input (NON-NEGOTIABLE)

1. Domain logic MUST NOT read the system clock. The current date MUST reach domain logic through a clock interface as an explicit as-of date.
2. Given the same as-of date and the same data, ARIAL MUST produce the same stages, alerts, and figures.
3. Financial dates MUST be calendar dates with no time component. Event timestamps MUST be stored in UTC.

**Rationale**: Makes temporal progression deterministic, repeatable across simulated servicing dates, and immune to host wall-clock or timezone differences.

### Article 4: Everything can be traced (NON-NEGOTIABLE)

1. Every extracted value MUST carry its source: document, page, and the text it was read from.
2. Every agent run, user action, alert change, stage change, and outbound communication MUST be written to an append-only audit log. Each entry MUST record the actor, a timestamp, and references to the input and the output.
3. Every agent output MUST record the model name, the model version, and the prompt version.
4. Application code MUST NOT update or delete audit records.

**Rationale**: Guarantees complete, tamper-evident lineage from source PDF passages and versioned model prompts through human decisions and outbound servicing actions.

### Article 5: Uncertainty is shown, not hidden (NON-NEGOTIABLE)

1. Every extracted field MUST carry a confidence score between 0 and 1.
2. A value below its confidence threshold, or a value that fails a consistency check, MUST go to a person. ARIAL MUST NOT accept it silently, fill it with a default, or guess.
3. A loan MUST NOT become active until every flagged field has been resolved by a person.
4. A loan term ARIAL cannot model (for example, a variable rate in the POC) MUST be flagged as unsupported rather than approximated.

**Rationale**: Prevents silent data corruption during document intake by surfacing low-confidence extractions and unsupported contract structures for explicit human resolution prior to loan activation.

### Article 6: Generated text is checked against facts (NON-NEGOTIABLE)

1. Text an agent drafts for a borrower MUST be grounded in a facts payload that deterministic code has assembled.
2. Before a message can be sent, every amount and date it contains MUST match a value in its facts payload. Any mismatch MUST be shown to the user and resolved first.
3. Legal notices, such as a notice of default, MUST be produced from fixed templates. A language model MUST NOT write them freely.

**Rationale**: Ensures outbound borrower communications never state unverified figures or dates and that formal legal notices strictly follow approved template wording.

### Article 7: Synthetic data and safe outputs only (NON-NEGOTIABLE)

1. The POC MUST use only synthetic borrowers, documents, contacts, and payment data.
2. Real customer data MUST NOT be committed to the repository, uploaded, or sent to a model.
3. Outbound email MUST go only to a local mail catcher. The application MUST refuse to start in demo or development mode if its mail host is not local.
4. All synthetic email domains MUST use the reserved `.example` domain.

**Rationale**: Eliminates customer data exposure risk and guarantees that development, test, and demonstration environments cannot transmit email to real external recipients.

### Article 8: Integration goes through ports (NON-NEGOTIABLE)

1. Every external dependency MUST be reached only through an interface: the servicing ledger, outbound mail, document storage, the language model, and the clock.
2. Replacing a mock with a real implementation MUST NOT require changes to domain code or agent code.
3. Actions that write MUST be idempotent. Repeating the same action MUST NOT create a duplicate effect.

**Rationale**: Isolates pure domain and agent logic from external infrastructure so POC mocks swap cleanly for production adapters and retried write operations remain side-effect safe.

### Article 9: Least privilege (NON-NEGOTIABLE)

1. Each agent MUST use only the tools and data its step needs. An agent MUST NOT have a tool that sends mail or changes loan state.
2. Users MUST see only the actions their role permits, and the API MUST enforce those permissions independently of the interface.
3. Secrets MUST NOT appear in code, prompts, logs, or the repository.

**Rationale**: Enforces defense-in-depth across AI agent tool boundaries, independent server-side role authorization, and credential hygiene.

### Article 10: The repository is the deliverable (NON-NEGOTIABLE)

1. All code, specifications, seed data, and documentation MUST live in a single GitHub repository, which is handed over with the demo.
2. A clean checkout MUST run the demo with one documented command.
3. Every change MUST reach `main` through a pull request that passes CI.
4. Architecture decisions MUST be recorded as ADRs in `docs/adr/`.
5. Engineering standards in `docs/spec-inputs/05-repository-and-engineering-standards.md` (`05-repository-and-engineering-standards.md`) MUST be enforced as binding.

**Rationale**: Ensures the repository is a complete, reproducible, review-gated handover artifact ready for evaluation and production continuation.

### Article 11: Tested behaviour (NON-NEGOTIABLE)

1. Every requirement tagged `[POC]` MUST have at least one automated test.
2. The domain engine (schedules, delinquency, fees, payoff, stages, alerts) MUST be tested against the expected values in `docs/spec-inputs/04-poc-scope-and-demo-data.md` (`04-poc-scope-and-demo-data.md`) and the schedule fixtures in `docs/spec-inputs/fixtures/` (`fixtures/`).
3. Tests MUST NOT call a live model. Recorded agent outputs MUST be used in their place.
4. The demo script MUST have an automated end-to-end test.

**Rationale**: Verifies functional coverage and cent-exact financial calculations deterministically in CI without live model cost, latency, or nondeterminism.

### Article 12: Build for the demo and design for production (NON-NEGOTIABLE)

1. Delivery MUST build the smallest slice that shows the full flow from PDFs to loan workspace to action.
2. `[POC]` items MUST be built. `[STRETCH]` items MUST be built only after the POC definition of done is met. `[LATER]` items MUST NOT be built.
3. Design MUST prefer one clear implementation over a configurable abstraction and MUST add an interface only where the specification pack names one.

**Rationale**: Focuses engineering effort on an end-to-end vertical slice with production-clean boundaries while preventing scope creep and speculative abstraction.

## Scope & Authority

1. These principles govern the entire ARIAL build (`PDF intake to loan servicing workspace`, superseding v1.0.0 `intake to Loan IQ booking`).
2. Every specification, implementation plan, task breakdown, test suite, and line of code MUST follow Articles 1 through 12.
3. Every `MUST` and `MUST NOT` statement in this constitution is non-negotiable. When any feature requirement, plan decision, or task conflicts with a constitutional principle, the principle MUST take priority.

## Quality Gates & Delivery Workflow

1. Feature specifications (`spec.md`), implementation plans (`plan.md`), and task lists (`tasks.md`) MUST pass a Constitution Check against Articles 1 through 12 before implementation proceeds.
2. Domain engine calculations MUST pass golden-fixture verification against `docs/spec-inputs/04-poc-scope-and-demo-data.md` and `docs/spec-inputs/fixtures/` before API or UI integration tasks are marked complete.
3. Continuous integration MUST enforce automated `[POC]` requirement tests using recorded agent outputs, engineering standards from `docs/spec-inputs/05-repository-and-engineering-standards.md`, and ADR coverage in `docs/adr/` on every pull request targeting `main`.

## Governance

1. **Supremacy**: This constitution supersedes conflicting project conventions, specifications, or ad-hoc implementation choices. Every `MUST` and `MUST NOT` rule is mandatory and non-negotiable; violations MUST be treated as blocking defects during `/speckit-plan`, `/speckit-analyze`, `/speckit-implement`, and pull request review.
2. **Amendment Procedure**: Changing this constitution MUST include a written rationale, an impact review of affected specifications, plans, tasks, and ADRs, an updated version and `Last Amended` date in `.specify/memory/constitution.md`, and approval via a pull request that passes CI.
3. **Versioning Policy**: Constitutional versions MUST follow Semantic Versioning (`MAJOR.MINOR.PATCH`):
   - `MAJOR`: Backward-incompatible governance changes, scope redefinitions, or removal/redefinition of non-negotiable rules.
   - `MINOR`: New articles, new governance sections, or materially expanded normative obligations.
   - `PATCH`: Wording clarifications, formatting fixes, or non-semantic refinements.
4. **Compliance Review**: Every pull request, architecture decision record, and Spec Kit feature cycle MUST verify adherence to Articles 1 through 12 and binding standards in `docs/spec-inputs/05-repository-and-engineering-standards.md`.

**Version**: 2.0.0 | **Ratified**: 2026-12-09 | **Last Amended**: 2026-12-10
