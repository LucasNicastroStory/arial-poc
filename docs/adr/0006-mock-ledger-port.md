# ADR-006: Mock servicing ledger behind a read-only port

- Status: Accepted
- Date: 2026-12-10
- Deciders: ARIAL POC team

## Context and problem

Origination PDFs contain no payment history, but the workspace must show payments, late payments and delinquency. The production servicing system is not yet chosen.

## Options considered

- Store payments in ARIAL's own tables
- Read payments through a read-only ledger port

## Decision

A read-only `Ledger` port supplies posted transactions. In the POC, `MockLedgerAdapter` (from F2) reads `seed/ledger/<loan_number>.json`. ARIAL never writes to the ledger.

## Consequences

- The production adapter can be written once the servicing source is known, without touching the domain.
- Seed ledgers are validated against `contracts/ledger.schema.json` in CI.
