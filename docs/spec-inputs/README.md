# ARIAL POC: Spec Input Pack v2.1

Version 2.1 adds seven seeded loans (so every journey stage has a loan), a six-package intake queue (US-21, FR-113, FR-114), and machine-readable seed data and expected values for all sixteen loans.

These are the input documents for spec-driven development of the ARIAL proof of concept in Antigravity.

**Status:** Fictional use case. Every borrower, person, document, payment, and threshold in this pack was invented for demonstration.

## What ARIAL does in this version

ARIAL reads a commercial loan's origination PDFs and builds a single workspace for that loan. The workspace holds terms, contacts, notice addresses, the amortization schedule with the principal and interest split of every payment, payment history, late payments, payoff, and journey stage. It also tells each role which reach-outs are due. Users act from the same place: they send emails, log calls, and initiate and approve defaults. Every action is controlled and audited.

### What changed from v1

| Area | v1 | v2 |
|---|---|---|
| Scope | Intake through underwriting to Loan IQ booking | PDF intake to a loan servicing workspace with actions |
| Removed | Spreading, policy checks, credit memo, booking | |
| Added | | Loan 360, schedules, delinquency, journey stages, alerts, outreach, default management |
| Payment data | Not needed | Comes from a mock servicing ledger, because origination PDFs do not contain payment history |
| Loan IQ | Booking target (mocked) | Not used. Listed as a possible read-only payment source for production |
| Value claim | $405MM for the full scope | Kept as a note only. It needs restating for this scope |

## Files

| # | File | Contains | Use in |
|---|---|---|---|
| 1 | `01-constitution.md` | Non-negotiable principles | Constitution step, once |
| 2 | `02-requirements.md` | What and why: personas, 4 features, 20 POC stories, FRs, business rules with exact formulas, NFRs | Specify step, one feature at a time |
| 3 | `03-architecture.md` | How: stack, diagrams, domain core, agents, data model, API, ports, screens | Plan step |
| 4 | `04-poc-scope-and-demo-data.md` | Seed loans with expected results to the cent, demo script, build order, definition of done | Plan, tasks, and acceptance |
| 5 | `05-repository-and-engineering-standards.md` | Repo layout, branching, code and test standards, CI, handover checklist | Plan and tasks, and the repo setup |
| — | `fixtures/expected_schedule_loan_<key>.csv` | Full amortization schedules for all sixteen loans (A to P) | Golden test fixtures |
| — | `fixtures/expected_values_2026-12-15.json` | Every expected figure, stage history, alert and intake flag per loan | Golden test fixtures |
| — | `fixtures/seed/` | Loan definitions, ledgers, users, lender, seeded communications and default cases | Seed data, copied into the repo |
| — | `fixtures/recorded-agent-outputs/` | Recorded AG-01 and AG-02 outputs for every document | Demo mode and tests |

## How to run it through Spec Kit

Run the constitution step once, then run each feature through the full cycle (specify, clarify, plan, tasks, analyze, implement) in order. Four focused features give the agent a cleaner context than one large spec.

| Order | Feature | Requirements in scope |
|---|---|---|
| 0 | Repository bootstrap | `05` sections 2, 7, 8. Constitution Art. 10 |
| 1 | F1 Document intake and loan activation | US-01 to US-05, US-21, FR-101 to FR-111, FR-113, FR-114, FR-901 to FR-905, BR-101 to BR-104 |
| 2 | F2 Loan 360 workspace | US-06 to US-12, FR-201 to FR-212, BR-201 to BR-208 |
| 3 | F3 Journey stages, alerts, and outreach | US-14 to US-18, FR-301 to FR-311, BR-301 to BR-306 |
| 4 | F4 Default management | US-19 to US-20, FR-401 to FR-408, BR-401 to BR-405 |

### Prompts

**Constitution**

> Create the project constitution from `docs/spec-inputs/01-constitution.md`. Every MUST is non-negotiable.

**Specify (repeat per feature, changing the feature and IDs)**

> Write the feature specification for F2 Loan 360 workspace from `docs/spec-inputs/02-requirements.md`. Include US-06 to US-12, FR-201 to FR-212, and BR-201 to BR-208 exactly as written, keeping every ID. Use section 6 of `04-poc-scope-and-demo-data.md` as acceptance examples. Exclude items tagged STRETCH or LATER. Do not choose technologies in the spec.

**Clarify**

> Resolve open questions in the spec using `docs/spec-inputs/`. Leave anything marked NEEDS CLARIFICATION in the inputs as an open question rather than guessing.

**Plan**

> Create the implementation plan for this feature using `docs/spec-inputs/03-architecture.md` as the technical direction and `05-repository-and-engineering-standards.md` as binding standards. Check the plan against the constitution.

**Tasks**

> Generate tasks from the plan. Domain logic and its golden tests come first, then application services, then API, then UI. Every task names the requirement IDs it covers.

**Implement**

> Implement the tasks in order. Open one pull request per task group. Do not mark a task complete until its tests pass in CI.

## Conventions

- **Stable IDs:** `US-xx` user stories, `FR-1xx` to `FR-4xx` functional requirements by feature, `FR-9xx` cross-cutting requirements, `BR-xxx` business rules, `AL-xx` alert rules, `NFR-xx` non-functional requirements, `AG-xx` agents, `D#` design decisions, `ADR-xxx` decision records.
- **Priority tags:** `[POC]` is built, `[STRETCH]` is built only after the definition of done is met, `[LATER]` is never built in the POC.
- **MUST, SHOULD, MAY** follow their usual requirements meanings.
- **`[NEEDS CLARIFICATION]`** marks open questions for the clarify step.

## Assumptions to confirm before the demo

1. Payment history comes from a mock servicing ledger. In production it would come from the client's servicing system, which is still an open question.
2. Loans are fixed-rate commercial term loans, paying monthly with 30/360 interest, with an optional balloon. Anything else is flagged as unsupported.
3. "Initiate default" is an internal, two-person workflow that produces a notice PDF. It does not accelerate the loan or update any servicing system.
4. Outreach is email (sent to a local mail catcher, never delivered) and call logging. Letters, except the default notice, are out of scope.
5. The stack is Google Cloud: Gemini through ADK, Python, FastAPI, Postgres, and React. Change `03-architecture.md` section 2 if the client stack differs.
6. Late charges, grace periods, cure periods, the escalation ladder, and the notice template are invented, not the client's policy.
