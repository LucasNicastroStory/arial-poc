# Feature Specification: F1 Document Intake and Loan Activation

**Feature Branch**: `002-doc-intake-activation`

**Created**: 2026-12-10

**Status**: Draft

**Input**: User description: "Write the feature specification for F1 Document intake and loan activation from `docs/spec-inputs/02-requirements.md`. Include US-01 to US-05 and US-21, FR-101 to FR-111, FR-113, FR-114, FR-901 to FR-905, and BR-101 to BR-104 exactly as written, keeping every ID. Use sections 3 to 7 of `docs/spec-inputs/04-poc-scope-and-demo-data.md` (the intake queue packages C, L, M, N, O, P, the seeded loans, and the recorded agent outputs) as acceptance examples. Exclude items tagged STRETCH or LATER. Do not choose technologies in the spec. F1 builds on F0 (specs/001-repo-foundation), which already provides the running stack, seed users, seed files and the 94 synthetic PDFs."

## Context

F1 turns a package of loan origination PDFs into a reviewed, active loan record. A Loan
Operations Analyst picks a package from the intake queue, or uploads one. ARIAL classifies each
document and checks the package is complete. It then extracts the loan's terms and contacts with
a confidence score and the exact source text for each field, and checks them for consistency. The
analyst reviews only the fields that need attention, resolves them, and activates the loan.

F1 also delivers the platform foundations every later feature relies on: roles and permissions,
the demo user switcher, the as-of date control, and an append-only audit log with a per-loan
timeline and export. The ten seeded portfolio loans are loaded through the same intake pipeline,
so they exist as active loans when F1 is done.

Requirement IDs are kept exactly as in the source: user stories `US-…`, functional requirements
`FR-1xx` and `FR-9xx`, and business rules `BR-1xx`. F1 does not introduce new requirement IDs.

## Clarifications

### Session 2026-12-10

Answered from `docs/spec-inputs/` and the fixtures.

- Q: In recorded mode, how does ARIAL find the stored classification and extraction for a file? → A: By prompt version and the file's SHA-256 hash (03 section 6). The hashes are those of the PDFs committed in `seed/pdf/`, because F0 regenerated the documents with identical text but different bytes from the files the recordings were made from. A file with no recording is reported as unprocessable.
- Q: Is the as-of date one shared setting for the whole demo, or chosen per user? → A: One shared setting. Any role can change it in demo mode (02 section 11, 03 section 9), it applies to everyone at once, and a reset returns it to the configured date (2026-12-15).
- Q: When does a late-arriving file, such as Loan C's guaranty, appear on its intake? → A: After the intake is first submitted, so it arrives after the rest of the package as in 04 section 6.3. It then stays available to add, with one action, until the loan is activated.
- Q: Is the live model mode part of F1, or only recorded outputs? → A: Both. Recorded is the default and is what the demo and every test use. Live mode calls the model through the same contract when credentials are configured, for rehearsal (04 section 3). It cannot be verified without credentials.
- Q: Who is the acting user when the web app first opens, and what happens to a request with no user? → A: The web app starts as Marcus Oyelaran, the ops analyst, because the demo opens with intake (04 section 8). Any request that does not name a known user is refused.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Pick a package from the intake queue (US-21) (Priority: P1)

As a Loan Operations Analyst, I want to see the loan packages waiting for intake and choose which
one to start, so that I can work the queue in the order that suits the day.

**Why this priority**: The queue is how the demo begins and how every intake in the POC starts.
Without it, nothing else in F1 can be shown.

**Independent Test**: As the ops analyst, open the intake queue and start Tonto Basin Timber Co.
An intake is created with all of the package's files, and the package shows as in progress.

**Acceptance Scenarios** (US-21, FR-113, FR-114):

1. **Given** the demo has just been reset, **When** the ops analyst opens the intake queue,
   **Then** six packages are listed newest first, each with borrower, loan number, principal,
   number of PDFs, date received and source: Verde Canyon Foods Co. (6 PDFs, received
   2026-12-14, Closing team (Tempe), note "Guaranty to follow from borrower counsel"), Tonto Basin
   Timber Co., Superstition Brewing Company, Pinal Agritech LLC, Cave Creek Fitness Clubs Inc. and
   Salt River Print Works Inc.
2. **Given** the queue, **When** the analyst chooses "Start intake" on a package, **Then** an intake
   is created with all of that package's files uploaded, and the package shows as in progress.
3. **Given** a package that has been started, **Then** it shows its intake status; **given** a
   package whose loan has been activated, **Then** it links to its loan; and neither can be started
   a second time.
4. **Given** Verde Canyon Foods Co. has been started and submitted, **Then** its held-back guaranty
   is shown on that intake as a late-arriving file, and it can be added with one action at any
   point until the loan is activated.
5. **Given** the queue, **Then** nothing on it reveals which packages contain problems.

---

### User Story 2 - Upload a package and check it is complete (US-01, US-02) (Priority: P1)

As a Loan Operations Analyst, I want to upload all of a loan's origination PDFs at once, and know
straight away whether any required document is missing, so that I can request it before going
further.

**Why this priority**: Classification and the completeness check are the first automated steps
of every intake, from the queue or from an upload.

**Independent Test**: Start Verde Canyon Foods Co. from the queue and submit it. Each document
shows its detected type and confidence, and the intake stops at `INCOMPLETE` naming the missing
guaranty.

**Acceptance Scenarios** (US-01, US-02, FR-101 to FR-104, FR-114, BR-101, BR-102):

1. **Given** I am an ops analyst, **When** I create a new loan intake and upload 1 to 20 PDFs,
   **Then** an intake is created with status `UPLOADED` and every file is listed.
2. **When** I submit the intake, **Then** classification starts and I can see progress for each
   document.
3. **Given** a file that is not a PDF, or one over 25 MB, **Then** it is rejected with a reason and
   the other files are kept.
4. **Given** a file identical to one already in the same intake, **Then** it is rejected as a
   duplicate and the other files are kept (FR-102).
5. **When** classification finishes, **Then** each document shows its detected type and a
   confidence score.
6. **Given** the rules in BR-101, **When** a required document is missing, **Then** the intake status
   is `INCOMPLETE` and each missing document is named. For Verde Canyon Foods Co. the message
   reads: "Loan agreement names Okafor Family Holdings LLC as guarantor. No guaranty found."
7. **When** I add the missing files and resubmit, **Then** only the new files are classified.
8. **Given** a classification below the threshold in BR-102, **Then** I can confirm or change the
   document type before extraction runs.

---

### User Story 3 - Review extracted data by exception (US-03) (Priority: P1)

As a Loan Operations Analyst, I want to see only the fields that need my attention, with the
source page beside them, so that review is quick.

**Why this priority**: Review by exception is the core promise of ARIAL: people check what is
uncertain instead of keying everything.

**Independent Test**: Complete Verde Canyon Foods Co.'s package and open Data Review. Exactly two
flags are listed first. Selecting each one opens the source PDF at the right page with the text
highlighted.

**Acceptance Scenarios** (US-03, FR-105 to FR-109, BR-102 to BR-104):

1. **Given** an intake in `DATA_REVIEW`, **When** I open it, **Then** fields that are low-confidence
   (BR-102), inconsistent (BR-103), or unsupported (BR-104) are listed first, each with its reason.
2. **When** I select any field, **Then** the source document opens at the right page, with the
   source text highlighted.
3. **When** I correct a value, **Then** the new value is saved, the original is kept, and the change
   is audited.
4. **While** any flagged field is unresolved, **Then** I cannot activate the loan.
5. **Given** Verde Canyon Foods Co., **Then** the two flags are: the grace period (10 days) at
   confidence 0.84, and the insured name "Verde Canyon Food Company" not matching the borrower.
   **When** I confirm 10 days, and accept the insured name with the reason "Same entity, trade name
   variant", **Then** both flags are resolved and activation becomes available.
6. **Given** Superstition Brewing Company, **Then** one flag is listed: the stated installment
   16,458.23 differs from the computed 16,548.23. **When** I correct it to 16,548.23, **Then** the
   flag clears.
7. **Given** Cave Creek Fitness Clubs Inc., **Then** one flag is listed: the agreement's loan amount
   1,250,000.00 differs from the note's principal 1,150,000.00. **When** I correct the agreement
   amount to 1,150,000.00, **Then** the flag clears.
8. **Given** Pinal Agritech LLC, **Then** two unsupported flags are listed, on rate type (variable)
   and on day count (Actual/360). These cannot be cleared by accepting them, and activation stays
   disabled.
9. **Given** Tonto Basin Timber Co. or Salt River Print Works Inc., **Then** no field is flagged and
   activation is available straight away.

---

### User Story 4 - Activate the loan (US-04) (Priority: P1)

As a Loan Operations Analyst, I want to activate the reviewed loan, so that it appears in the
portfolio with its schedule and status.

**Why this priority**: Activation is the outcome of intake. Every later feature reads the loan
record it creates.

**Independent Test**: Resolve Verde Canyon Foods Co.'s two flags and activate. A loan 4100-0117 is
created with status `ACTIVE`, 60 scheduled installments ending in a balloon on 2027-03-01, and its
ledger transactions linked.

**Acceptance Scenarios** (US-04, FR-110, FR-111, BR-201 as used by FR-110):

1. **When** every flag is resolved and I activate, **Then** a loan record is created, its
   contractual schedule is computed (BR-201), and its status becomes `ACTIVE`.
2. **On** activation, ARIAL looks up the loan number in the servicing ledger. **If** it finds a
   match, payments are linked. **If** it does not, the loan shows a "No payment data" warning and
   only the contractual schedule. (Every seed package has ledger data, so the "No payment data"
   path is covered by automated tests.)
3. **On** activation, the journey stage and alerts are evaluated as of the current as-of date.
   (See Assumptions: the stage and alert rules arrive in F3; until then activation records that the
   evaluation is pending.)
4. **Given** a loan number that already exists, **When** I try to activate an intake for it,
   **Then** activation is rejected and the existing loan is named.
5. **Given** Verde Canyon Foods Co. is activated, **Then** its computed schedule has installments 1
   to 59 of 9,319.66 (installment 1 due 2022-04-01) and a final balloon installment 60 of
   1,079,183.97 due 2027-03-01, and matches `fixtures/expected_schedule_loan_C.csv` to the cent.
6. **Given** any activated loan, **Then** its record holds the confirmed field values, its contacts
   (borrower primary and secondary, borrower notice, guarantors, insurance agent, bank RM), links to
   its source documents and the ledger link, and an analyst can open a summary of it.
7. **Given** an intake I should not activate (for example Pinal Agritech LLC, whose terms are
   unsupported), **When** I decline it with a reason, **Then** its status becomes `DECLINED`, the
   reason is audited, and the queue shows the package as waiting again so it can be restarted
   later. Declining without a reason is refused (Constitution I).

---

### User Story 5 - Roles, demo user switcher and as-of date (FR-903 to FR-905) (Priority: P2)

As a presenter, I want to switch between the five demo users and set the as-of date, so that I can
show each role's view and move time forward, while ARIAL enforces what each role may do.

**Why this priority**: Every action in F1 to F4 is checked against a role. The switcher and as-of
control are needed for the demo script but not for a single intake.

**Independent Test**: Switch to Dana Whitfield (RM) and try to start an intake: it is refused. Switch
to Marcus Oyelaran (ops analyst): it is allowed. Change the as-of date: the header shows the new
date.

**Acceptance Scenarios** (FR-903, FR-904, FR-905, section 11 of 02):

1. **Given** demo mode, **Then** a user switcher in the header lists the five seed users, the web
   app starts as Marcus Oyelaran (ops analyst), and choosing another user makes every following
   action run as that user. A request that does not name a known user is refused.
2. **Given** a user without the right role, **When** they try an action, **Then** ARIAL refuses it,
   even if the request does not come from the web app. In F1, only the ops analyst can see the
   queue and intakes, start an intake, upload documents, resolve flags, activate or decline; every
   role can view loan summaries and their documents; only the credit officer and the auditor can
   view and export the audit timeline.
3. **Given** demo mode, **When** any user changes the as-of date in the header, **Then** the new
   date applies to everyone at once, every calculation uses it, and the change is audited. A reset
   returns it to the configured date (2026-12-15).
4. **Given** demo mode is off, **Then** neither the user switcher nor the as-of control is available.

---

### User Story 6 - See the audit history (US-05) (Priority: P2)

As an Auditor, I want a time-ordered history of everything that happened to a loan, so that I can
evidence control.

**Why this priority**: Auditability is a constitutional requirement and is shown in the demo, but a
loan must exist before its history matters.

**Independent Test**: After activating Verde Canyon Foods Co., switch to the auditor, open the loan's
audit timeline and export it. Every agent run and user action from the intake appears in order.

**Acceptance Scenarios** (US-05, FR-901, FR-902):

1. **Then** every agent run, user action, field correction, alert change, stage change, outreach,
   and default decision appears in time order. (In F1: agent runs, intake actions, flag
   resolutions, field corrections, activation, as-of changes. Later features add theirs.)
2. **Then** each entry shows the actor, time, action, and links to its input and output. Agent
   entries also show the model and prompt version.
3. **When** I export, **Then** I get one loan's history as JSON.
4. **Given** any audit entry, **Then** no user action can change or delete it.

---

### User Story 7 - Seeded portfolio loaded through intake (Priority: P2)

As a presenter, I want the ten seeded loans to be in the portfolio after every reset, created the
same way as a live intake, so that the demo starts from a realistic portfolio with a full history.

**Why this priority**: F2 to F4 need active loans to show. Loading them through the real pipeline
proves the pipeline and gives each one an audit history.

**Independent Test**: Run the reset. Ten loans (A, B, D, E, F, G, H, I, J, K) exist with status
`ACTIVE`, each with a computed schedule that matches its expected schedule file, and the six queue
packages are still waiting.

**Acceptance Scenarios** (04 section 5):

1. **Given** a reset, **Then** the ten seeded packages are each taken through intake with recorded
   agent outputs, any flags are resolved by the system actor `seed`, and each loan is activated.
2. **Then** each seeded loan's schedule matches `fixtures/expected_schedule_loan_<key>.csv` to the
   cent, and each audit entry names `seed` as the actor, except agent runs, which name the
   agent (AG-01 or AG-02) as Constitution IV requires.
3. **Given** seeding has already run, **When** it runs again, **Then** no loan or audit entry is
   duplicated.

### Edge Cases

- A package with more than 20 PDFs, or an upload that would take an intake past 20: the extra
  files are rejected with a reason and the rest are kept (FR-101).
- A file whose name ends in `.pdf` but whose content is not a PDF: rejected as not a PDF.
- The same file uploaded twice in one intake: the second is rejected as a duplicate (FR-102). The
  same file in two different intakes is allowed.
- A loan agreement that names no guarantor (its text reads "Guarantors: None"): no guaranty is
  required under BR-101.
- A document classified as `OTHER`: kept and listed, not extracted, and does not count toward
  completeness.
- Two documents classified as the same required type (for example two notes): both are kept and
  flagged for the analyst to confirm which one applies.
- An agent step fails partway (for example a recorded output is missing): the failing document is
  marked failed with the reason, and the analyst can retry that step without restarting the intake
  (NFR-08).
- A file is uploaded in recorded mode that has no recorded output: it is marked as unprocessable
  with a plain reason ("No recorded output for this file in recorded mode"), and the rest of the
  intake continues.
- A flag is resolved, then the value it depends on is corrected: the checks run again and the flag
  can reopen.
- Activation is attempted twice at the same moment: exactly one loan is created.
- Starting a queue package that is already in progress, or already activated: refused, and the
  existing intake or loan is shown.
- The as-of date is changed while an intake is open: the intake is unaffected; the new date applies
  to calculations from then on.
- The servicing ledger contains transactions dated after the as-of date: they are linked but not
  applied until the as-of date reaches them (BR-202 applies in F2).

## Requirements *(mandatory)*

### Functional Requirements

Quoted from `docs/spec-inputs/02-requirements.md` section 9, with the IDs unchanged.

- **FR-101**: MUST accept 1 to 20 PDF files of up to 25 MB each per intake.
- **FR-102**: MUST store each file with its SHA-256 hash and reject an exact duplicate within the
  same intake.
- **FR-103**: MUST classify each document into one type from section 10.1, with a confidence score.
- **FR-104**: MUST produce a completeness report against BR-101 and stop at `INCOMPLETE` when
  anything is missing.
- **FR-105**: MUST extract the fields in section 10.2, each with value, confidence, document, page,
  and source text.
- **FR-106**: MUST run the consistency checks in BR-103 and the support checks in BR-104.
- **FR-107**: MUST list flagged fields first and show the source page beside the field.
- **FR-108**: MUST keep the original extracted value when a person corrects it.
- **FR-109**: MUST block activation while any flag is unresolved.
- **FR-110**: MUST compute the contractual schedule on activation and link servicing ledger data by
  loan number.
- **FR-111**: MUST reject activation if the loan number already exists.
- **FR-113**: MUST list packages waiting for intake and start an intake from a chosen package, as in
  US-21.
- **FR-114**: MUST let a user add a package's late-arriving files to its open intake.
- **FR-901**: MUST write an append-only audit event for every action listed in US-05.
- **FR-902**: MUST provide an audit timeline per loan and a JSON export.
- **FR-903**: MUST enforce the permissions in section 11 in the API.
- **FR-904**: MUST take the as-of date from the clock port. In demo mode, a control in the header
  changes it.
- **FR-905**: MUST provide a demo user switcher in demo mode only.

Out of scope for F1: FR-112 (scanned or image-only PDFs) is tagged `LATER`.

### Business Rules

Quoted from `docs/spec-inputs/02-requirements.md` section 12.1, with the IDs unchanged.

- **BR-101**: A package is complete when it contains at least one `PROMISSORY_NOTE`, one
  `LOAN_AGREEMENT`, one `LOAN_APPLICATION`, and one `GUARANTY` for each guarantor the loan
  agreement names. Completeness is checked again after extraction, once the guarantors are known.
- **BR-102**: Thresholds: a document classification below 0.80 is flagged; an extracted field below
  0.90 is flagged.
- **BR-103**: Consistency checks. Each failure flags the fields involved: (a) the borrower legal name
  matches across all documents, ignoring case, punctuation, and the suffixes Inc, LLC, Co, Corp, and
  Company; (b) the principal on the note equals the loan amount in the agreement; (c) the stated
  installment on the note is within 1.00 of the payment BR-201 computes; (d) the maturity date on
  the note equals the due date of the final installment BR-201 computes; (e) every guarantor named
  in the agreement has a matching guaranty; (f) the insured name on the insurance certificate
  matches the borrower; (g) the tax ID matches wherever it appears.
- **BR-104**: Supported terms in the POC: fixed rate, 30/360 day count, monthly payments, level
  principal and interest payments, an optional balloon. Any other value is flagged as unsupported,
  and the loan cannot be activated.

F1 also applies **BR-201** (contractual schedule, from 02 section 12.2), because FR-110 and BR-103
(c) and (d) need it. F2 owns the rest of section 12.2.

### Intake statuses

`UPLOADED` → `CLASSIFYING` → `EXTRACTING` → `DATA_REVIEW` → `ACTIVE`, with `INCOMPLETE` reached from
`CLASSIFYING` when a required document is missing, or from `EXTRACTING` when a guaranty is missing
for a named guarantor. Adding files to an `INCOMPLETE` intake and resubmitting returns it to
`CLASSIFYING` for the new files only (03 section 7.1). When a classification falls below the
BR-102 threshold, the intake pauses at `CLASSIFICATION_REVIEW` until a person confirms or changes
the type, then extraction runs (US-02). Any intake that is not yet `ACTIVE` can be declined with a
reason, which ends it at `DECLINED` (Constitution I: every decision point offers decline).

### Resolving a flag

Each flag is resolved in one of three ways, and each resolution is audited with the user and time:

- **Confirm**: the extracted value is correct (for example, the grace period of 10 days).
- **Correct**: enter a new value. The original is kept (FR-108) and the checks run again.
- **Accept with a reason**: keep the value and record why (for example, "Same entity, trade name
  variant"). A reason is required.

An unsupported flag (BR-104) cannot be confirmed or accepted. It can only be cleared by correcting
the value to a supported one, if the document was read wrongly.

### Roles and permissions used in F1

From 02 section 11, for the actions that exist in F1:

| Action | Ops Analyst | RM | Collections | Credit Officer | Auditor |
|---|---|---|---|---|---|
| Start an intake from the queue, upload documents, resolve flags, activate or decline (02 section 11; viewing the queue and intakes goes with it, as in 03 section 9) | Yes | | | | |
| View loan summaries and their documents | Yes | Yes | Yes | Yes | Yes |
| View and export the audit timeline | | | | Yes | Yes |
| Change the as-of date (demo mode only) | Yes | Yes | Yes | Yes | Yes |

### Key Entities

- **Intake queue package**: A loan package waiting for intake: key, borrower, loan number,
  principal, the files available on arrival, files that arrive later, date received, source, and an
  optional note (02 section 10.4). Read from the seed files in the POC.
- **Intake**: One attempt to turn a package into a loan (ending `ACTIVE` or `DECLINED`): its status, the package it came from (if
  any), who started it, and its documents, fields, flags and completeness report.
- **Intake document**: One uploaded file: name, size, SHA-256 hash, detected type, classification
  confidence, whether the type was confirmed or changed by a person, and its processing state.
- **Extracted field**: One value read from a document: key, label, value, confidence, document,
  page and source text, plus the original value if a person corrected it.
- **Flag**: A reason a field needs attention: low confidence (BR-102), a named consistency check
  (BR-103 a to g), or unsupported (BR-104). It records the fields involved, its resolution, the
  resolving user, the time and any reason.
- **Completeness report**: The required document types found and missing under BR-101, including
  one guaranty per named guarantor.
- **Loan**: The activated record: loan number, borrower, status `ACTIVE`, the confirmed field
  values, links to its source documents, its ledger link status, and its computed contractual
  schedule (02 section 10.5).
- **Contact**: A person or party linked to a loan, with role (borrower primary, borrower secondary,
  borrower notice, guarantor, insurance agent, relationship manager), name, title, email, phone and
  address, and the document it came from.
- **Scheduled installment**: One row of the contractual schedule: number, due date, opening balance,
  payment, interest, principal, closing balance, and the interest and principal percentages.
- **Audit event**: An append-only record of one action: actor (a user, an agent, or `seed`), time,
  action, the loan or intake it concerns, and references to its input and output. Agent events also
  record the model and prompt version.
- **User**: One of the five seed users, with a role. Created in F0.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An ops analyst takes Verde Canyon Foods Co. from the queue to an active loan,
  including adding the late guaranty and resolving both flags, in under 5 minutes of clicking, with
  processing of the package finishing within 3 minutes (NFR-01).
- **SC-002**: For all six queue packages, the flags raised match the expected review items in 04
  section 6 exactly: two for C, none for L and P, one for M, two unsupported for N, one for O. No
  other field is flagged.
- **SC-003**: Every activated loan's contractual schedule matches its expected schedule file to the
  cent: the ten seeded loans and C, L, M (after correction), O (after correction) and P.
- **SC-004**: Pinal Agritech LLC cannot be activated by any user or any route.
- **SC-005**: Every role-restricted action in F1 is refused for every role that lacks it, whether
  attempted from the web app or directly.
- **SC-006**: A loan's audit export lets an auditor reconstruct every step of its intake, in order,
  with actor and time, without any other source (NFR-05).
- **SC-007**: After a reset, the ten seeded loans are active and the six queue packages are waiting,
  every time.
- **SC-008**: Zero fields are keyed by hand to activate any of the sixteen packages; people only
  confirm, correct or accept flagged fields (SM-5).

## Assumptions

- F0 is in place: the running stack, the five seed users, the seed files in `seed/` and the 94
  generated PDFs in `seed/pdf/`.
- The demo runs in recorded mode: classification and extraction results come from the recorded
  agent outputs in `seed/llm-recordings/`, found by prompt version and the hash of the committed
  PDF (see Clarifications). A live mode that calls the model is built to the same contract and used
  only when credentials are configured, for rehearsal; F1's acceptance tests use recorded mode only
  (Constitution: no live model in tests).
- Uploading files by hand (US-01) works in recorded mode for files that are documents from one of
  the sixteen packages. Any other file is reported as unprocessable in recorded mode.
- The recorded outputs already contain the planted low-confidence value for Loan C (grace period at
  0.84). No other recorded field is below 0.90, and no recorded classification is below 0.80, so
  the BR-102 classification path is exercised by automated tests rather than by the demo packages.
- Journey stages (BR-301) and alerts (BR-302 to BR-304) are specified in F3. In F1, activation
  records that stage and alert evaluation is pending; F3 evaluates them for every active loan,
  including those activated in F1. This keeps US-04's third scenario traceable without pulling F3
  rules into F1.
- Payment application, delinquency, late charges and payoff (BR-202 to BR-208) are F2. F1 only
  links the ledger transactions to the loan by loan number.
- F1 shows an activated loan as a simple summary (key terms, contacts, documents, schedule and
  ledger link). The full Loan 360 workspace and the portfolio view are F2.
- Seeded communications (`activity.json`) and default cases (`default_cases.json`) are loaded by F3
  and F4, which own those records.
- The system actor `seed` is not a user. It cannot sign in or be chosen in the switcher, and it
  appears only as the actor on seeding events.
- Seeded loans are loaded in key order (A, B, D to K), and the queue order is newest received
  first, as in 04 section 6.6.
- Open question carried from the inputs (02 section 15), not decided here: the production source of
  payment history (Loan IQ, a core banking system, or a data warehouse). F1 reads the mock ledger
  through a port so the answer does not change F1.
