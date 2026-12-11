# Architecture decision records

In [MADR](https://adr.github.io/madr/) format. Add a new record for any decision that changes the
architecture; never edit an accepted one, supersede it.

| ADR | Decision | Status |
|---|---|---|
| [ADR-001](0001-monorepo.md) | Monorepo for backend, frontend, seed data and specs | Accepted |
| [ADR-002](0002-deterministic-domain-core.md) | Deterministic domain core; agents handle text only | Accepted |
| [ADR-003](0003-postgresql-in-docker-compose.md) | PostgreSQL 16 in Docker Compose, with Alembic migrations | Accepted |
| [ADR-004](0004-money-as-decimal.md) | Money as Decimal, NUMERIC and decimal strings | Accepted |
| [ADR-005](0005-injected-clock-and-as-of-date.md) | Injected clock and a configured as-of date | Accepted |
| [ADR-006](0006-mock-ledger-port.md) | Mock servicing ledger behind a read-only port | Accepted |
| [ADR-007](0007-mailpit-for-outbound-email.md) | Mailpit for outbound email | Accepted |
| [ADR-008](0008-template-rendered-legal-notices.md) | Template-rendered legal notices | Accepted |
| [ADR-009](0009-gemini-adk-with-recorded-outputs.md) | Gemini through ADK, with recorded outputs for tests and the demo | Accepted |
| [ADR-010](0010-permissive-pdf-libraries.md) | Permissive PDF libraries (pdfplumber and pypdfium2 instead of PyMuPDF) | Accepted |
| [ADR-011](0011-google-genai-for-single-call-agents.md) | Gemini through the google-genai SDK for single-call agents | Accepted |
