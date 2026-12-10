# ADR-004: Money as Decimal, NUMERIC and decimal strings

- Status: Accepted
- Date: 2026-12-10
- Deciders: ARIAL POC team

## Context and problem

Binary floating point cannot represent most cents exactly. A loan schedule computed with floats drifts by cents, which a bank will notice (Constitution Article 2.2).

## Options considered

- Floats
- Integer cents
- Decimal throughout

## Decision

Money is `decimal.Decimal` in Python, `NUMERIC(18,2)` in the database, and a decimal string such as `"9319.66"` in JSON. Rounding is explicit, half-up, at the points the business rules define. The web app formats the strings and never does money arithmetic.

## Consequences

- No floating-point error anywhere in the chain.
- Reviewers reject any `float` in money code (PR checklist).
- JSON clients must treat money as strings.
