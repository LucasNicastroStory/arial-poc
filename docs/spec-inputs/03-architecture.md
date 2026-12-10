# ARIAL Architecture and Technical Solution

This file sets the technical direction for the ARIAL proof of concept and covers **how** it is built. Requirements live in `02-requirements.md` and are referenced here by ID. Repository and engineering standards live in `05-repository-and-engineering-standards.md`.

All content is fictional and written for a proof of concept.

---

## 1. Architecture summary

ARIAL follows a ports-and-adapters design with three parts:

1. **A deterministic domain core.** Pure functions compute schedules, payment application, delinquency, late charges, payoff, journey stages, alerts, and default eligibility. The core takes no framework imports, makes no I/O calls, and never reads the clock.
2. **A small agent layer.** Agents handle only the work that needs a language model: classifying documents, extracting fields, writing the loan brief, and drafting outreach emails. Agents have no tools that send mail or change loan state.
3. **Adapters at the edges.** Postgres, the document store, a mock servicing ledger, outbound email to a local mail catcher, Gemini, and the clock each connect through an adapter.

People act through a React web app. Application services orchestrate each use case, enforce permissions and maker-checker, and write the audit log.

### Design decisions

| # | Decision | Reason | ADR |
|---|---|---|---|
| D1 | Domain logic is pure Python with no framework dependencies | Correct, testable, and reproducible numbers (Constitution Art. 2, 3) | ADR-002 |
| D2 | Agents read and write text only. They never calculate figures or take actions | Constitution Art. 1, 2, 9 | ADR-002 |
| D3 | The as-of date comes in through a clock port | Deterministic demo and tests. Time travel in demo mode | ADR-005 |
| D4 | Computed state is derived on read and cached. Inputs are the source of truth | No drift between figures and data | ADR-002 |
| D5 | Postgres runs in Docker Compose, with Alembic migrations | Matches production behaviour while keeping a one-command start | ADR-003 |
| D6 | Money is a Python `Decimal`, `NUMERIC(18,2)` in the database, and a string in JSON | No floating-point error anywhere (Constitution Art. 2.2) | ADR-004 |
| D7 | Outbound email goes over SMTP to Mailpit, a local mail catcher with a web UI | Real send path in the demo without any risk of real delivery | ADR-007 |
| D8 | The notice of default is a Jinja2 HTML template rendered to PDF | Fixed legal wording (Constitution Art. 6.3) | ADR-008 |
| D9 | The servicing ledger is an in-process mock adapter reading seed JSON | Origination PDFs have no payment history. The production source is still open | ADR-006 |
| D10 | Monorepo with backend, frontend, seed data, and specs | One handover artifact (Constitution Art. 10) | ADR-001 |

## 2. Technology stack

| Layer | POC choice | Production target `[LATER]` |
|---|---|---|
| Language | Python 3.12 | Same |
| Python tooling | uv, ruff, mypy (strict), pytest, import-linter | Same |
| API | FastAPI, Pydantic v2 | FastAPI on Cloud Run |
| Persistence | PostgreSQL 16, SQLAlchemy 2.0, Alembic | Cloud SQL for PostgreSQL |
| Agent framework | Google Agent Development Kit (ADK) | ADK on Vertex AI Agent Engine |
| Model | Gemini on Vertex AI. Model ID set by the `ARIAL_MODEL` environment variable | Same, with a pinned version |
| PDF reading | Gemini multimodal PDF input. PyMuPDF renders pages and locates text for highlights | Document AI for volume |
| Document store | Local volume behind the `DocumentStore` port | Cloud Storage |
| Servicing ledger | `MockLedgerAdapter` reading `seed/ledger/*.json` | Read-only adapter to the client's servicing source |
| Outbound email | SMTP to Mailpit | Bank-approved email service |
| PDF generation | Jinja2 and WeasyPrint | Same |
| Web app | React 18, TypeScript (strict), Vite, TanStack Query, React Router, Recharts | Same, behind Identity-Aware Proxy |
| Frontend tooling | pnpm, ESLint, Prettier, Vitest, Playwright | Same |
| Auth | Demo user switcher that sends `X-User-Id`. Demo mode only | Bank SSO through OIDC |
| Packaging | Docker Compose: `db`, `api`, `web`, `mailpit` | Cloud Run services |
| CI | GitHub Actions | Same, plus deployment pipelines |

## 3. System context

```mermaid
flowchart LR
    OPS["Loan Ops Analyst"]
    RM["Relationship Manager"]
    COL["Collections Specialist"]
    CO["Credit Officer"]
    AUD["Auditor"]

    subgraph ARIAL["ARIAL"]
        WEB["Web App"]
        API["ARIAL API"]
    end

    LLM["Gemini on Vertex AI"]
    LEDGER["Servicing Ledger - mocked in POC"]
    MAIL["Mailpit - local mail catcher"]

    OPS --> WEB
    RM --> WEB
    COL --> WEB
    CO --> WEB
    AUD --> WEB
    WEB --> API
    API -->|"classify, extract, draft"| LLM
    API -->|"read payments"| LEDGER
    API -->|"send email"| MAIL
```

## 4. Component architecture

```mermaid
flowchart TB
    subgraph PRES["Presentation"]
        WEB["React Web App"]
    end

    subgraph API_L["API layer - FastAPI"]
        ROUTERS["Routers and request schemas"]
        AUTHZ["Permission guard"]
    end

    subgraph APP_L["Application layer - use cases"]
        INTAKE["Intake service"]
        LOANVIEW["Loan view service"]
        ALERTSVC["Alert service"]
        OUTREACH["Outreach service"]
        DEFAULTSVC["Default case service"]
        AUDITSVC["Audit service"]
    end

    subgraph DOMAIN["Domain core - pure Python"]
        SCHED["Schedule BR-201"]
        APPLY["Payment application BR-202, BR-203"]
        DELQ["Delinquency and late charges BR-204, BR-206"]
        PAYOFF["Payoff BR-205"]
        STAGE["Journey stage BR-301"]
        RULES["Alert rules BR-302 to BR-304"]
        DEFRULES["Default rules BR-401 to BR-405"]
        CHECKS["Consistency and support checks BR-103, BR-104"]
        FACTS["Facts payload and fact check BR-305"]
    end

    subgraph AGENTS_L["Agent layer - ADK"]
        AG1["AG-01 Classifier"]
        AG2["AG-02 Extractor"]
        AG3["AG-03 Loan Brief"]
        AG4["AG-04 Outreach Drafter"]
    end

    subgraph PORTS["Adapters"]
        DB[("Postgres")]
        DOCS[("Document store")]
        LEDGER["Mock ledger adapter"]
        SMTP["SMTP adapter"]
        CLOCK["Clock adapter"]
        LLM["Gemini via ADK"]
        PDF["Notice renderer"]
    end

    WEB --> ROUTERS
    ROUTERS --> AUTHZ
    AUTHZ --> INTAKE
    AUTHZ --> LOANVIEW
    AUTHZ --> ALERTSVC
    AUTHZ --> OUTREACH
    AUTHZ --> DEFAULTSVC
    AUTHZ --> AUDITSVC

    INTAKE --> AG1
    INTAKE --> AG2
    INTAKE --> CHECKS
    LOANVIEW --> SCHED
    LOANVIEW --> APPLY
    LOANVIEW --> DELQ
    LOANVIEW --> PAYOFF
    LOANVIEW --> STAGE
    LOANVIEW --> AG3
    ALERTSVC --> RULES
    OUTREACH --> FACTS
    OUTREACH --> AG4
    DEFAULTSVC --> DEFRULES

    AG1 --> LLM
    AG2 --> LLM
    AG3 --> LLM
    AG4 --> LLM

    INTAKE --> DOCS
    INTAKE --> DB
    LOANVIEW --> LEDGER
    LOANVIEW --> CLOCK
    ALERTSVC --> DB
    OUTREACH --> SMTP
    DEFAULTSVC --> PDF
    DEFAULTSVC --> DB
    AUDITSVC --> DB
```

Dependency rule, enforced by import-linter: `domain` imports nothing from `application`, `adapters`, `agents`, or `api`. `agents` does not import `adapters`, except the LLM client. `api` calls only `application`.

## 5. Domain core

Pure functions over immutable inputs. Signatures below are indicative.

```python
def build_schedule(terms: NoteTerms) -> Schedule: ...                       # BR-201
def apply_payments(schedule: Schedule, txns: list[LedgerTxn],
                   terms: NoteTerms, as_of: date) -> AppliedSchedule: ...     # BR-202, BR-203, BR-206
def delinquency(applied: AppliedSchedule, as_of: date) -> Delinquency: ...  # BR-204
def payoff_estimate(applied: AppliedSchedule, terms: NoteTerms,
                    as_of: date) -> PayoffEstimate: ...                      # BR-205
def journey_stage(snapshot: LoanSnapshot, as_of: date) -> Stage: ...        # BR-301
def stage_history(loan: LoanInputs, as_of: date) -> list[StageSpan]: ...    # BR-301 replay
def evaluate_alerts(snapshot: LoanSnapshot, existing: list[Alert],
                    as_of: date) -> AlertChanges: ...                        # BR-302 to BR-304
def default_eligibility(snapshot: LoanSnapshot) -> Eligibility: ...         # BR-401
def build_facts(snapshot: LoanSnapshot, alert: Alert | None) -> Facts: ...
def fact_check(text: str, facts: Facts) -> list[UnmatchedValue]: ...        # BR-305
def check_consistency(fields: ExtractedFieldSet,
                      computed: Schedule | None) -> list[Flag]: ...          # BR-103, BR-104
```

`LoanSnapshot` bundles a loan's terms, applied schedule, delinquency, payoff, contacts, default cases, and promises, all as of one date. Every screen and agent works from a snapshot.

## 6. Agents

Each agent is an ADK agent with one job, a structured output schema, temperature 0, and a versioned prompt in `backend/src/arial/agents/prompts/`. The application layer calls agents. Agents never call each other.

| ID | Agent | Input | Output schema | Tools | Requirements |
|---|---|---|---|---|---|
| AG-01 | Classifier | One PDF | `Classification {doc_type, confidence, rationale}` | `read_pdf` | FR-103 |
| AG-02 | Extractor | One classified PDF and its type's field list | `Extraction {fields: [{key, value, confidence, page, source_text}]}` | `read_pdf` | FR-105 |
| AG-03 | Loan Brief | Facts payload for the loan | `LoanBrief {points: [{text, source_refs}]}` | None | FR-210 |
| AG-04 | Outreach Drafter | Facts payload, alert, recipient, channel | `OutreachDraft {subject, body}` | None | FR-306 |
| AG-05 | Loan Q&A `[STRETCH]` | Question, document text, facts payload | `Answer {text, citations}` | `search_loan_documents` | FR-213 |

Agent rules:

1. Output that does not validate against its schema is retried once. If it fails again, the step fails visibly.
2. AG-03 and AG-04 receive figures only as a facts payload. Their prompts tell them to use only those figures. BR-305 enforces this on AG-04 output. The loan brief runs the same check and drops any point that fails it.
3. No agent may produce a recommendation about credit or default.
4. Every agent run is audited with the model ID, prompt version, input reference, and output reference.
5. In demo mode and in tests, a `RecordedLLM` adapter replays stored outputs keyed by prompt version and input hash.

## 7. Processing flows

### 7.1 Intake status

```mermaid
stateDiagram-v2
    [*] --> UPLOADED
    UPLOADED --> CLASSIFYING: submit
    CLASSIFYING --> INCOMPLETE: required document missing
    CLASSIFYING --> EXTRACTING: package complete
    INCOMPLETE --> CLASSIFYING: files added and resubmitted
    EXTRACTING --> INCOMPLETE: guaranty missing for a named guarantor
    EXTRACTING --> DATA_REVIEW: extraction and checks done
    DATA_REVIEW --> ACTIVE: all flags resolved and activated
    ACTIVE --> [*]
```

### 7.2 Intake sequence

```mermaid
sequenceDiagram
    autonumber
    actor OPS as Ops Analyst
    participant WEB as Web App
    participant INT as Intake service
    participant AG as Agents
    participant DOM as Domain core
    participant LED as Ledger adapter
    participant DB as Postgres

    OPS->>WEB: Upload PDFs and submit
    WEB->>INT: POST /intakes/{id}/submit
    INT->>AG: AG-01 classify each PDF
    AG-->>INT: Classifications
    INT->>DOM: Completeness BR-101
    INT->>AG: AG-02 extract fields
    AG-->>INT: Extractions with sources
    INT->>DOM: build_schedule and check_consistency
    DOM-->>INT: Flags
    INT->>DB: Save fields and flags, status DATA_REVIEW
    OPS->>WEB: Resolve flags, activate
    WEB->>INT: POST /intakes/{id}/activate
    INT->>DB: Create loan, contacts, documents
    INT->>LED: Fetch transactions by loan number
    INT->>DOM: Stage history and alerts as of D
    INT->>DB: Save stage history and alerts
    INT-->>WEB: Loan ID
```

### 7.3 Journey stages

```mermaid
stateDiagram-v2
    [*] --> ONBOARDING
    ONBOARDING --> PERFORMING: first installment due and paid
    ONBOARDING --> EARLY_DELINQUENCY: first installment missed
    PERFORMING --> EARLY_DELINQUENCY: DPD 1
    PERFORMING --> MATURING: 90 days to maturity
    MATURING --> EARLY_DELINQUENCY: DPD 1
    EARLY_DELINQUENCY --> PERFORMING: cured
    EARLY_DELINQUENCY --> MATURING: cured within 90 days of maturity
    EARLY_DELINQUENCY --> DELINQUENT: DPD 30
    DELINQUENT --> PERFORMING: cured
    DELINQUENT --> DEFAULT_REVIEW: DPD 90
    DEFAULT_REVIEW --> DELINQUENT: partly cured
    DEFAULT_REVIEW --> DEFAULT_PENDING_APPROVAL: default initiated
    DEFAULT_PENDING_APPROVAL --> IN_DEFAULT: approved
    DEFAULT_PENDING_APPROVAL --> DEFAULT_REVIEW: rejected or withdrawn
    PERFORMING --> PAID_OFF: principal repaid
    MATURING --> PAID_OFF: principal repaid
    IN_DEFAULT --> [*]
    PAID_OFF --> [*]
```

The diagram is a guide. BR-301's precedence table is the specification.

### 7.4 Outreach from an alert

```mermaid
sequenceDiagram
    autonumber
    actor U as RM or Collections
    participant WEB as Web App
    participant OUT as Outreach service
    participant DOM as Domain core
    participant AG4 as AG-04 Drafter
    participant SMTP as SMTP to Mailpit
    participant DB as Postgres

    U->>WEB: Reach out on alert, choose recipient
    WEB->>OUT: POST /loans/{id}/outreach/drafts
    OUT->>DOM: build_facts
    OUT->>AG4: Draft with facts
    AG4-->>OUT: Subject and body
    OUT->>DOM: fact_check
    OUT-->>WEB: Draft with unmatched values highlighted
    U->>WEB: Edit, confirm, send
    WEB->>OUT: POST /outreach/{draft_id}/send
    OUT->>DOM: fact_check again
    OUT->>SMTP: Send
    OUT->>DB: Outreach SENT, alert ACTIONED, audit
```

### 7.5 Default initiation and approval

```mermaid
sequenceDiagram
    autonumber
    actor COL as Collections Specialist
    actor CO as Credit Officer
    participant WEB as Web App
    participant DEF as Default case service
    participant DOM as Domain core
    participant PDF as Notice renderer
    participant DB as Postgres

    COL->>WEB: Initiate default
    WEB->>DEF: GET /loans/{id}/default-cases/preview
    DEF->>DOM: default_eligibility and evidence
    DEF->>PDF: Render draft notice
    DEF-->>WEB: Evidence and notice preview
    COL->>WEB: Enter reason, submit
    WEB->>DEF: POST /loans/{id}/default-cases
    DEF->>DB: Case PENDING_APPROVAL, audit
    CO->>WEB: Review case
    CO->>WEB: Approve with reason
    WEB->>DEF: POST /default-cases/{case_id}/decision
    DEF->>DEF: Check approver is not initiator and holds credit_officer
    DEF->>PDF: Render final notice
    DEF->>DB: Case APPROVED, notice stored, alerts superseded, AL-10 opened, audit
    DEF-->>WEB: Stage IN_DEFAULT
```

## 8. Data model

```mermaid
erDiagram
    INTAKE ||--o{ DOCUMENT : contains
    INTAKE ||--o{ EXTRACTED_FIELD : produces
    INTAKE ||--o| LOAN : activates
    DOCUMENT ||--o{ EXTRACTED_FIELD : sources
    LOAN ||--o{ CONTACT : has
    LOAN ||--o{ STAGE_SPAN : has
    LOAN ||--o{ ALERT : has
    LOAN ||--o{ OUTREACH : has
    LOAN ||--o{ PROMISE_TO_PAY : has
    LOAN ||--o{ DEFAULT_CASE : has
    LOAN ||--o{ AUDIT_EVENT : has
    ALERT |o--o{ OUTREACH : actioned_by
    DEFAULT_CASE ||--o| DOCUMENT : notice
    USER ||--o{ AUDIT_EVENT : acts
```

| Entity | Key fields |
|---|---|
| `Intake` | `id`, `status`, `created_by`, `created_at`, `loan_id` |
| `Document` | `id`, `intake_id`, `loan_id`, `filename`, `storage_key`, `sha256`, `doc_type`, `doc_type_confidence`, `doc_type_confirmed_by`, `page_count`, `generated` (true for notices) |
| `ExtractedField` | `id`, `intake_id`, `document_id`, `key`, `value`, `original_value`, `confidence`, `page`, `source_text`, `flags` (JSON list of `{code, message}`), `resolved_by`, `resolved_at` |
| `Loan` | `id`, `loan_number` (unique), `borrower_legal_name`, `terms` (JSON, validated `NoteTerms`), `agreement` (JSON), `rm_user_id`, `funding_date`, `status`, `ledger_linked`, `activated_at` |
| `Contact` | `id`, `loan_id`, `role` (`BORROWER_PRIMARY`, `BORROWER_SECONDARY`, `SIGNER`, `GUARANTOR`, `NOTICE_BORROWER`, `NOTICE_LENDER`, `INSURANCE_AGENT`, `BANK_RM`), `name`, `organisation`, `title`, `email`, `phone`, `address`, `source_field_id`, `edited_by` |
| `StageSpan` | `id`, `loan_id`, `stage`, `start_date`, `end_date` (nullable) |
| `Alert` | `id`, `loan_id`, `rule_id`, `anchor`, `key` (unique), `severity`, `owner_role`, `status`, `reason_facts` (JSON), `due_date`, `opened_on`, `snoozed_until`, `closed_on`, `closed_reason`, `actioned_by_outreach_id` |
| `Outreach` | `id`, `loan_id`, `alert_id`, `channel` (`EMAIL`, `CALL`), `contact_id`, `subject`, `body`, `facts` (JSON), `unmatched_confirmed` (JSON), `call_outcome`, `status` (`DRAFT`, `SENT`, `LOGGED`), `sent_at`, `created_by`, `message_id` |
| `PromiseToPay` | `id`, `loan_id`, `outreach_id`, `promised_date`, `promised_amount`, `status` (`OPEN`, `KEPT`, `BROKEN`) |
| `DefaultCase` | `id`, `loan_id`, `status`, `evidence` (JSON snapshot), `initiated_by`, `initiated_at`, `initiator_reason`, `decided_by`, `decided_at`, `decision_reason`, `notice_document_id`, `notice_sent_on`, `notice_sent_method` |
| `AuditEvent` | `id`, `loan_id` (nullable), `intake_id` (nullable), `occurred_at` (UTC), `actor_type` (`USER`, `AGENT`, `SYSTEM`), `actor_id`, `action`, `entity`, `entity_id`, `before` (JSON), `after` (JSON), `model_id`, `prompt_version` |
| `User` | `id`, `name`, `role`, `email` |

Notes:

- Money columns are `NUMERIC(18,2)` and rates are `NUMERIC(9,6)`.
- `AuditEvent` is insert-only. A database trigger rejects `UPDATE` and `DELETE`, and the repository has no methods for them.
- Schedule, delinquency, and payoff are not stored. They are computed from `Loan.terms`, ledger transactions, and the as-of date.

## 9. API

Base path `/api/v1`. JSON throughout. Money is a decimal string such as `"119516.17"`. Dates use ISO 8601. In demo mode, the acting user is sent in the `X-User-Id` header. Errors follow RFC 9457 problem details.

| Method | Path | Purpose | Roles | Requirements |
|---|---|---|---|---|
| GET | `/intake-queue` | Packages waiting for intake, with status | ops_analyst | FR-113 |
| POST | `/intake-queue/{key}/start` | Create an intake from a package and upload its files | ops_analyst | FR-113 |
| POST | `/intakes/{id}/late-files` | Add a package's late-arriving files | ops_analyst | FR-114 |
| POST | `/intakes` | Create an intake | ops_analyst | FR-101 |
| POST | `/intakes/{id}/documents` | Upload PDFs (multipart) | ops_analyst | FR-101, FR-102 |
| POST | `/intakes/{id}/submit` | Classify and extract | ops_analyst | FR-103 to FR-106 |
| GET | `/intakes/{id}` | Status, documents, completeness | ops_analyst | FR-104 |
| PATCH | `/intakes/{id}/documents/{doc_id}` | Confirm or change the document type | ops_analyst | US-02 |
| GET | `/intakes/{id}/fields` | Fields, flagged first | ops_analyst | FR-107 |
| PATCH | `/intakes/{id}/fields/{field_id}` | Accept or correct a field | ops_analyst | FR-108 |
| POST | `/intakes/{id}/activate` | Create the loan | ops_analyst | FR-109 to FR-111 |
| GET | `/documents/{doc_id}/file` | Stream the PDF | all | FR-203 |
| GET | `/loans` | Portfolio with filters | all | FR-201 |
| GET | `/loans/{id}` | Loan 360 snapshot | all | FR-202 |
| GET | `/loans/{id}/schedule` | Applied schedule | all | FR-205 |
| GET | `/loans/{id}/schedule.csv` | Schedule export | all | FR-207 |
| GET | `/loans/{id}/payments` | Ledger transactions and late summary | all | FR-208 |
| GET | `/loans/{id}/payoff` | Payoff estimate | all | FR-209 |
| GET | `/loans/{id}/brief` | Loan brief | all | FR-210 |
| GET | `/loans/{id}/contacts` | Contacts | all | FR-204 |
| POST | `/loans/{id}/contacts` | Add a contact | ops_analyst, rm, collections | FR-204 |
| PATCH | `/loans/{id}/contacts/{contact_id}` | Edit a contact | ops_analyst, rm, collections | FR-204 |
| GET | `/loans/{id}/timeline` | Stage history and events | all | FR-301 |
| GET | `/alerts` | Work queue for the caller's role | rm, collections | FR-305 |
| GET | `/loans/{id}/alerts` | Alerts for one loan | all | FR-303 |
| POST | `/alerts/{alert_id}/snooze` | Snooze | owner role | FR-310 |
| POST | `/alerts/{alert_id}/dismiss` | Dismiss | owner role | FR-310 |
| POST | `/loans/{id}/outreach/drafts` | Draft an email | rm, collections | FR-306 |
| PATCH | `/outreach/{outreach_id}` | Edit the draft or confirm unmatched values | rm, collections | BR-305 |
| POST | `/outreach/{outreach_id}/send` | Send | rm, collections | FR-307 |
| POST | `/loans/{id}/calls` | Log a call | rm, collections | FR-309 |
| GET | `/loans/{id}/communications` | Communications timeline | all | FR-308 |
| GET | `/loans/{id}/default-cases/preview` | Eligibility, evidence, notice preview | collections | FR-401 to FR-403 |
| POST | `/loans/{id}/default-cases` | Initiate | collections | FR-401 |
| POST | `/default-cases/{case_id}/withdraw` | Withdraw | collections, initiator only | US-19 |
| POST | `/default-cases/{case_id}/decision` | Approve or reject | credit_officer | FR-404, FR-405 |
| POST | `/default-cases/{case_id}/notice-sent` | Mark the notice as sent | collections | FR-407 |
| GET | `/loans/{id}/audit` | Audit timeline | credit_officer, auditor | FR-902 |
| GET | `/loans/{id}/audit/export` | JSON export | credit_officer, auditor | FR-902 |
| GET | `/system/as-of` | Current as-of date | all | FR-904 |
| PUT | `/system/as-of` | Set the as-of date (demo mode only) | all | FR-904 |

Every POST that changes state accepts an `Idempotency-Key` header. A repeated key returns the original response.

## 10. Ports and adapters

| Port | POC adapter | Production adapter `[LATER]` |
|---|---|---|
| `Clock` | `ConfiguredClock`: reads `ARIAL_AS_OF_DATE`, can be changed in demo mode | `SystemClock` in the bank's time zone |
| `IntakeQueue` | `SeedIntakeQueue`: reads `seed/loans/*.json` packages that have a `queue` entry, and their generated PDFs | Document drop folder or closing system |
| `ServicingLedger` | `MockLedgerAdapter`: reads `seed/ledger/{loan_number}.json` | Read-only adapter to the client's servicing source |
| `Mailer` | `SmtpMailer` pointed at Mailpit. Refuses non-local hosts unless `ARIAL_ENV=prod` | Bank email service |
| `DocumentStore` | `LocalDocumentStore` on a Docker volume | `GcsDocumentStore` |
| `LLM` | `GeminiClient` through ADK. `RecordedLLM` in tests and demo mode | Same |
| `NoticeRenderer` | `WeasyPrintRenderer` | Same |

```python
class ServicingLedger(Protocol):
    def get_transactions(self, loan_number: str) -> list[LedgerTxn] | None: ...

class Mailer(Protocol):
    def send(self, message: OutboundEmail, idempotency_key: str) -> SentReceipt: ...

class Clock(Protocol):
    def today(self) -> date: ...
```

## 11. Web app

### 11.1 Screens

| Screen | Primary roles | Contents | Stories |
|---|---|---|---|
| Portfolio | All | Loan table, filters, alert counts | US-06 |
| My Work | RM, Collections | Alerts for my role, grouped by severity | US-15 |
| Intake queue | Ops Analyst | Waiting packages, Start intake, status of started ones | US-21 |
| New Intake | Ops Analyst | Upload, document list, completeness, add late-arriving files | US-01, US-02 |
| Data Review | Ops Analyst | Flagged fields on the left, PDF viewer with highlight on the right, Activate | US-03, US-04 |
| Loan 360 | All | Tabs: Overview, Schedule, Payments, Contacts, Documents, Communications, Timeline, Audit | US-07 to US-14 |
| Outreach drawer | RM, Collections | Recipient, draft, fact-check highlights, Send | US-16 |
| Default case | Collections, Credit Officer | Evidence, notice preview, reason, Submit or Approve/Reject | US-19, US-20 |
| Audit | Credit Officer, Auditor | Event list, export | US-05 |

A header bar on every page shows the as-of date and, in demo mode, a date control and the user switcher.

### 11.2 Loan 360 overview layout

```text
+--------------------------------------------------------------------------------------+
| Saguaro Ridge Logistics LLC   Loan 4100-0388   [DEFAULT_REVIEW]   105 DPD            |
| RM: Dana Whitfield                                       As of 15 Dec 2026           |
+--------------------------------------------------------------------------------------+
| Outstanding principal | Past due        | Next installment     | Payoff estimate     |
| 2,087,967.39          | 161,364.38      | 1 Jan 2027 37,526.60 | 2,161,224.25        |
| 13.00% repaid         | 4 inst + fees   | 35.85% int / 64.15%  | Estimate            |
+--------------------------------------------------------------------------------------+
| ALERTS                                         | LOAN BRIEF                          |
| [CRITICAL] AL-06 Default review   due today   | - 84-month term loan, 8.10% fixed  |
|   105 DPD; 4 installments unpaid since 1 Sep   | - Personal guaranty: R. Montoya    |
|   [Initiate default] [Log call] [Snooze]       | - 4 missed installments ...        |
+------------------------------------------------+-------------------------------------+
| KEY TERMS (each links to source)               | CONTACTS                            |
| Principal 2,400,000.00 | Rate 8.10% fixed      | Rafael Montoya, Managing Member     |
| 84 installments | Maturity 1 Jun 2032          |   Borrower primary, Guarantor       |
| Late charge 5% after 10 days                   | Notice: 2250 Freightway Dr, Phoenix |
| Default rate +5.00% | Cure period 10 days      | Jenna Pike, Controller              |
+------------------------------------------------+-------------------------------------+
| PRINCIPAL vs INTEREST PER PAYMENT (stacked bars) with BALANCE (line)                 |
+--------------------------------------------------------------------------------------+
```

## 12. Security, audit, observability

| Concern | POC approach |
|---|---|
| Authentication | Demo user switcher. Disabled unless `ARIAL_DEMO_MODE=1` |
| Authorisation | Permission guard on every route, following section 11 of the requirements. Tested per role |
| Maker-checker | Enforced in the default case service and checked again in a database constraint (`decided_by <> initiated_by`) |
| Audit | Written by application services in the same transaction as the change |
| Outbound safety | Mailer refuses non-local SMTP hosts outside production. Recipients are limited to loan contacts |
| Secrets | `.env` is git-ignored and `.env.example` is committed. gitleaks runs in pre-commit and in CI |
| Logging | Structured JSON with `request_id`, `loan_id`, and `user_id`. No document text or email bodies in logs |
| Data | Synthetic only. The application refuses to start with `ARIAL_ENV=prod` in this codebase |

## 13. Production target `[LATER]`

For discussion with the client. Not built.

```mermaid
flowchart LR
    USERS["Bank users"] --> IAP["SSO and Identity-Aware Proxy"]
    IAP --> WEB["Web App - Cloud Run"]
    WEB --> API["ARIAL API - Cloud Run"]
    API --> SQL[("Cloud SQL")]
    API --> GCS[("Cloud Storage")]
    API --> AE["Agents - Vertex AI Agent Engine"]
    AE --> GEM["Gemini on Vertex AI"]
    API --> INT["Bank integration layer"]
    INT --> SERV["Servicing system - for example Loan IQ - read only"]
    API --> MAIL["Bank email service"]
    API --> BQ[("BigQuery audit archive")]
```

## 14. Testing approach

| Level | Scope | Tooling | Notes |
|---|---|---|---|
| Unit: domain | Every BR-2xx, BR-3xx, and BR-4xx rule | pytest, Hypothesis | Golden tests against `fixtures/expected_schedule_loan_*.csv` and the expected values in `04-poc-scope-and-demo-data.md`. Property tests check that principal sums to the original amount and that balances never go negative |
| Unit: agents | Prompt assembly, schema validation, fact check | pytest | Uses `RecordedLLM` |
| Integration | API, permissions per role, maker-checker, idempotency, audit writes, migrations | pytest, Postgres service container | One test per FR at minimum |
| Contract | Ledger adapter against seed JSON schema | pytest | Ensures the mock and production adapters share a contract |
| Frontend | Components and formatting (money as strings) | Vitest, Testing Library | |
| End to end | The demo script | Playwright against `docker compose` | Runs on `main` and on PRs labelled `e2e` |
| Accessibility | Key screens | axe through Playwright | NFR-07 |

## 15. Requirement traceability

| Requirements | Components |
|---|---|
| FR-101 to FR-111 | Intake service, AG-01, AG-02, consistency and support checks, Data Review screen |
| FR-201 to FR-212 | Loan view service, schedule, payment application, delinquency, payoff, AG-03, Loan 360 screen |
| FR-301 to FR-311 | Alert service, journey stage, alert rules, outreach service, AG-04, fact check, SMTP mailer |
| FR-401 to FR-408 | Default case service, default rules, notice renderer |
| FR-901 to FR-905 | Audit service, permission guard, clock adapter, demo controls |
