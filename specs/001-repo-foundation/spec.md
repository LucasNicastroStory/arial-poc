# Feature Specification: F0 Repository Foundation

**Feature Branch**: `001-repo-foundation`

**Created**: 2026-12-10

**Status**: Draft

**Input**: User description: "F0 Repository foundation. Sources: docs/spec-inputs/05-repository-and-engineering-standards.md sections 2, 4, 7 and 8; Constitution Article 10; and sections 3, 4, 5 and 7 of docs/spec-inputs/04-poc-scope-and-demo-data.md. Scope: the monorepo skeleton; a one-command demo start with the database, API, web app and local mail catcher running and healthy; the make targets; CI checks; pre-commit hooks; seed users; and the synthetic PDF generator for all sixteen loans. No business features. This feature is developer-facing, so the standards in 05 are its requirements."

## Clarifications

### Session 2026-12-10

- Q: Must generated PDFs be byte-identical between runs, or is identical extracted text enough? → A: Identical extracted text is the requirement (FR-008, User Story 2 scenario 3). File metadata such as creation date is fixed so files are stable too, but tests compare text.
- Q: Which components does the health view cover? → A: The data store, the service, the web app and the local mail catcher (FR-004).
- Q: Does F0 include roles, the user switcher, audit or the as-of control? → A: No. F0 loads the five seed users only. Roles, the switcher, audit and the as-of control are F1 (FR-901 to FR-905).
- Q: Which laptop operating systems must the start command support? → A: macOS and Linux natively, and Windows through WSL2, documented in the runbook. Pending confirmation of the presenter's own laptop.

## User Scenarios & Testing *(mandatory)*

This feature has no banking functionality. Its users are the presenter who runs the demo, the
engineers who build F1 to F4 on top of it, and the client team who receives the repository at
handover. Every later feature depends on it.

### User Story 1 - Start the whole demo environment with one command (Priority: P1)

The presenter clones the repository onto a laptop that has only the container runtime and `make`
installed, runs one documented command, and within minutes has every part of the system running:
the data store, the service, the web app and the local mail catcher. The web app opens to a shell
page that shows each component's health and the demo's as-of date, and the seed users are loaded.

**Why this priority**: Constitution "Development Workflow and Quality Gates" requires a clean
checkout to start the demo with one documented command. Without it nothing else can be shown or
tested end to end.

**Independent Test**: On a clean checkout, run the start command and open the printed web address.
The shell page reports all four components healthy and lists the five seed users.

**Acceptance Scenarios**:

1. **Given** a clean checkout and a running container runtime, **When** the presenter runs the
   start command, **Then** the data store, service, web app and mail catcher all start, database
   migrations apply, seed users load, and the command prints the web app and mail catcher addresses.
2. **Given** the environment is running, **When** the presenter opens the web app, **Then** a shell
   page shows each component as healthy and shows the as-of date 15 Dec 2026.
3. **Given** the environment is already running, **When** the start command is run again, **Then**
   it completes without error and without duplicating seed data.
4. **Given** the environment is running, **When** the presenter runs the reset command, **Then** all
   stored data and documents are wiped and re-seeded to the starting state.
5. **Given** the container runtime is not running, **When** the start command is run, **Then** it
   stops with a plain message saying the runtime must be started first.

---

### User Story 2 - Generate the synthetic loan document packages (Priority: P1)

An engineer runs one command and gets the origination PDF package for every one of the sixteen
synthetic loans defined in `docs/spec-inputs/fixtures/seed/loans/`. Each PDF has an extractable
text layer, the synthetic-data footer on every page, and prints each field with exactly the text
that the recorded agent outputs expect, so recorded and live extraction see the same words.

**Why this priority**: Intake (F1) and the demo script cannot run without the packages, and the
recorded agent outputs are only valid if the PDFs say exactly what they claim.

**Independent Test**: Run the generator. Count the PDFs per loan against each seed definition, and
for every field in `docs/spec-inputs/fixtures/recorded-agent-outputs/`, confirm its `source_text`
appears on the stated page of the generated PDF.

**Acceptance Scenarios**:

1. **Given** the sixteen seed definitions, **When** the generator runs, **Then** it writes one PDF
   per document listed in each definition (94 PDFs in total) into the seed PDF folder.
2. **Given** a generated PDF, **When** its text is extracted, **Then** every page carries
   "SYNTHETIC DATA. FOR DEMONSTRATION ONLY." and every recorded field's source text appears on its
   recorded page.
3. **Given** the same inputs, **When** the generator runs twice, **Then** the extracted text of
   every PDF is identical between runs.
4. **Given** Loan C's definition, **When** the generator runs, **Then** the guaranty is generated
   but marked as held back, the insured name on the certificate reads "Verde Canyon Food Company",
   and the grace-period clause is in small print.

---

### User Story 3 - Automatic quality gates on every change (Priority: P2)

Every pull request automatically runs the checks the standards require: formatting and lint, strict
type checks, unit and integration tests against a real database, database migrations up and down,
frontend checks and build, and security scans for secrets and vulnerable dependencies. A failing
check blocks the merge. Engineers can run the same checks locally with one command each, and
pre-commit hooks catch the common problems before a commit is made.

**Why this priority**: The constitution requires every change to reach `main` through a pull
request that passes CI. Features F1 to F4 rely on these gates to stay correct.

**Independent Test**: Open a pull request containing a deliberate lint error and a failing test.
Both checks fail and the merge is blocked. Fix them and the checks pass.

**Acceptance Scenarios**:

1. **Given** a pull request, **When** it is opened, **Then** every required check in 05 section 7
   runs and reports a result.
2. **Given** any required check fails, **When** someone tries to merge, **Then** the merge is
   blocked.
3. **Given** an engineer's machine, **When** they run the test, lint and format commands, **Then**
   the same checks run locally, and tests make no live model calls.
4. **Given** a staged file containing a secret-like string or a `.env` file, **When** the engineer
   commits, **Then** the pre-commit hook blocks the commit.

---

### User Story 4 - Repository ready for handover (Priority: P3)

The client team receiving the repository finds a README with a five-minute quickstart, a demo
runbook, a changelog, a confidentiality notice, the first architecture decision records, and the
spec inputs and Spec Kit artifacts in their agreed places.

**Why this priority**: The repository is the deliverable. These documents can grow with later
features, but their structure is set now.

**Independent Test**: A person who has not seen the project follows the README on a clean machine
and starts the demo without asking for help.

**Acceptance Scenarios**:

1. **Given** the repository, **When** a reviewer opens it, **Then** the folder layout matches 05
   section 2, and README, CONTRIBUTING, CHANGELOG, NOTICE, `.env.example`, the demo runbook and
   ADR-001 to ADR-009 exist.
2. **Given** the README, **When** a new person follows its quickstart, **Then** they reach the
   running shell page using only the steps written there.

---

### Edge Cases

- A port the environment needs is already in use: the start command fails with a message naming
  the port and how to change it.
- The start command is interrupted half-way: running it again recovers without manual cleanup.
- A seed definition references a document type the generator does not know: the generator stops
  with an error naming the loan and document, and writes nothing partial for that loan.
- A seed file is edited so that a recorded source text no longer matches the PDF: the generator's
  self-check fails and names the field.
- The mail host is configured to anything other than the local mail catcher in demo or
  development mode: the service refuses to start (Constitution VII).
- The service is started without the database reachable: its health check reports the database
  as down rather than crashing the web app.

## Requirements *(mandatory)*

### Functional Requirements

Source for every requirement: `docs/spec-inputs/05-repository-and-engineering-standards.md`
(sections 2, 4, 7, 8) and Constitution "Development Workflow and Quality Gates", unless stated.

- **FR-001**: The repository MUST follow the folder layout in 05 section 2, with
  `docs/spec-inputs/` holding the spec pack unchanged.
- **FR-002**: A single documented start command (`make demo`) MUST build and start the data store,
  the service, the web app and the local mail catcher, apply migrations, load seed data, and print
  the addresses to open.
- **FR-003**: The repository MUST provide reset, test, end-to-end, lint, format and docs commands
  as listed in 05 section 8.
- **FR-004**: Each running component MUST expose a health status, and the web app shell MUST show
  the status of all four components and the as-of date.
- **FR-005**: The as-of date MUST come from configuration, defaulting to 2026-12-15 in demo mode
  (04 section 3), and MUST NOT be read from the system clock by domain code (Constitution III).
- **FR-006**: Seeding MUST load the five users in `fixtures/seed/users.json` and copy the seed
  definitions, ledgers, activity, default cases and recorded agent outputs from
  `docs/spec-inputs/fixtures/` into the repository's seed folder. Re-running seeding MUST NOT
  create duplicates.
- **FR-007**: The document generator MUST produce one text-based PDF per document in each of the
  sixteen seed definitions (04 section 7), with the synthetic footer on every page.
- **FR-008**: For every field in `fixtures/recorded-agent-outputs/`, the generated PDF MUST contain
  that field's `source_text` on the recorded page. The generator MUST verify this after writing
  and fail if any field does not match.
- **FR-009**: The generated PDFs MUST be committed to the repository so the demo works without
  running the generator.
- **FR-010**: Every pull request MUST run the required checks in 05 section 7, and a failing
  required check MUST block merging to `main`.
- **FR-011**: Tests MUST run without network access to any model and MUST NOT call a live model
  (Constitution "Development Workflow and Quality Gates").
- **FR-012**: Pre-commit hooks MUST run the checks listed in 05 section 8, including secret scanning
  and blocking `.env` files.
- **FR-013**: The service MUST refuse to start in demo or development mode if the mail host is not
  the local mail catcher (Constitution VII).
- **FR-014**: Configuration MUST come from environment variables documented in `.env.example`, and
  the service MUST refuse to start with invalid configuration. No secrets in the repository
  (Constitution IX).
- **FR-015**: The repository MUST contain README (with quickstart), CONTRIBUTING, CHANGELOG, NOTICE,
  a demo runbook, and ADR-001 to ADR-009 as listed in 05 section 9.
- **FR-016**: Container images MUST run as non-root users and base images MUST be pinned (05
  section 10).
- **FR-017**: A CI check MUST fail if any tax ID in the seed data lacks the synthetic `00-` prefix
  (05 section 10).

### Key Entities

- **Seed loan definition**: One synthetic loan: its documents and their field values, any
  held-back documents, any forced confidence values, and its intake-queue entry if it is not seeded.
- **Recorded agent output**: For one document, the recorded classification and the recorded
  extraction of every field with value, confidence, page and source text.
- **Ledger file**: The mock servicing ledger transactions for one loan number.
- **Seed user**: One of the five demo users with a role.
- **Generated document package**: The PDFs produced for one loan from its seed definition.
- **Component health**: The up or down status of the data store, service, web app and mail catcher.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On a clean laptop with only the container runtime and `make` installed, the demo is
  running within 10 minutes of cloning, and within 2 minutes on later starts.
- **SC-002**: 100% of the 94 generated PDFs pass the source-text check, and 100% of pages carry the
  synthetic footer.
- **SC-003**: The full set of required checks completes on a pull request in under 15 minutes.
- **SC-004**: A deliberately broken change (lint error, failing test, committed secret) is blocked
  in 100% of attempts.
- **SC-005**: A reviewer new to the project starts the demo from the README alone, with zero
  questions.

## Assumptions

- The presenter's laptop runs a container runtime (for example Docker Desktop) and `make`. Windows
  users run the commands from a terminal that provides `make`; the runbook states how.
- The GitHub repository is created by the owner and connected before the first pull request.
  Until then, CI configuration is written and checked locally but cannot run on GitHub.
- The web app shell in this feature shows health and the as-of date only. Users, roles, the user
  switcher, audit and the as-of control are F1 (FR-901 to FR-905).
- Live model credentials are not available. The model client is configured for recorded outputs,
  and live mode is exercised only when credentials are supplied later.
- Licence and code ownership at handover follow the SOW and remain an open question
  (`02-requirements.md` section 15).
