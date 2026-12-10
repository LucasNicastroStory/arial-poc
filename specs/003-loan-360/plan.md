# Implementation Plan: F2 Loan 360 Workspace

**Branch**: `003-loan-360` | **Date**: 2026-12-10 | **Spec**: [spec.md](./spec.md)

## Summary

Two pure domain modules carry every figure: `domain/servicing.py` (BR-202 payment application,
BR-203 status, BR-204 delinquency, BR-205 payoff, BR-206 late charges, BR-207, BR-208) and
`domain/stage.py` (BR-301 stage as of D, and the stage history F3 will display). A prototype run
against all sixteen loans reproduced every value in `expected_values_2026-12-15.json`, including
stage history, with no mismatches.

The application layer builds a loan snapshot on every read: terms from the loan, transactions from
the `ServicingLedger` port, default cases from the database, D from the clock. Nothing computed is
stored. The API exposes the portfolio, the Loan 360 snapshot, schedule (JSON and CSV), payments,
payoff, contacts (read, add, edit) and the brief. The web app gets a portfolio page and a Loan 360
page with tabs: Overview, Schedule (table and chart), Payments, Contacts, Documents, Audit.

The loan brief is AG-03. The application builds a facts payload; a `BriefWriter` port writes the
points. Recorded mode uses a deterministic template writer (model `template`); live mode uses
Gemini with a versioned prompt. Every point passes a fact check (amounts and dates must be in the
facts payload) or is dropped. Briefs are cached by the hash of their facts, so a brief is written
again only when the as-of date or the loan's data changes, and each write is audited.

## Technical Context

**Language/Version**: Python 3.12, TypeScript 6 strict. Unchanged.

**Primary Dependencies**: No new runtime dependencies. The schedule chart is a small hand-written
SVG component (research R3).

**Storage**: PostgreSQL. Migration `0003_loan360`: `default_cases` (read-only in F2, seeded),
`loan_briefs` (cache), new contact columns (`origin`, `original`, `updated_by`, `updated_at`).

**Testing**: Golden tests for all sixteen loans against `expected_values_2026-12-15.json` and the
schedule CSVs; property tests for payment application; integration tests per endpoint; the
permission matrix extended; Vitest for the new pages; Playwright for demo steps 1, 7 and 8.

**Performance Goals**: Portfolio under 2 seconds for the ten seeded loans (SC-003); Loan 360
under 1 second. Snapshots compute in milliseconds; no caching is needed at this scale.

**Constraints**: Domain stays pure; money is Decimal; the ledger is read-only; D comes from the
clock port. Briefs never invent figures.

## Constitution Check

| Principle | How F2 complies | Status |
|---|---|---|
| I. People decide, agents prepare | AG-03 only summarises. It has no tools and makes no credit or default recommendation | Pass |
| II. Deterministic numbers | Every figure is a pure function of terms, ledger and D; golden-tested to the cent | Pass |
| III. Time is an input | D is an argument everywhere in the domain; changing the as-of date recomputes everything | Pass |
| IV. Everything is traceable | Terms link to source page; contact edits keep the original and are audited; brief runs are audited with writer and prompt version | Pass |
| V. Uncertainty is surfaced | "No payment data" warning; ledger data issues (overpayments) shown; payoff labelled an estimate | Pass |
| VI. Generated text is checked against facts | Brief points with an amount or date not in the facts payload are dropped | Pass |
| VII. Synthetic data only | Contact emails must end in `.example` | Pass |
| VIII. Integration through ports | Ledger, clock and brief writer are ports | Pass |
| IX. Least privilege | Contact edits limited to ops, RM, collections; everything else read-only | Pass |

## Project Structure

```text
backend/src/arial/
├── domain/servicing.py, stage.py, brief.py        # new, pure
├── application/loan_service.py                     # snapshot assembly, portfolio, contacts
├── application/brief_service.py                    # facts payload, writer, fact check, cache
├── application/ports.py                            # + BriefWriter
├── adapters/llm/brief_template.py                  # recorded-mode writer
├── agents/briefer.py, prompts/ag03-brief-v1.md     # live-mode writer (AG-03)
├── adapters/db/models.py                           # + DefaultCase, LoanBrief, contact columns
├── seed/portfolio.py                               # + seeded default cases
└── api/routes/loans.py, contacts.py                # endpoints below
frontend/src/features/
├── portfolio/PortfolioPage.tsx
└── loan360/Loan360Page.tsx, Overview.tsx, ScheduleTab.tsx, ScheduleChart.tsx,
    PaymentsTab.tsx, ContactsTab.tsx, SourceDrawer.tsx, Brief.tsx
```

## Phases

0. Research (research.md): stage placement, brief writer in recorded mode, chart, contact edits.
1. Design: data-model.md, contracts/api-f2.openapi.yaml, contracts/permissions.md, quickstart.md.
2. Tasks: domain first with golden tests, then storage and seeding, services and API, brief, UI,
   end-to-end.
