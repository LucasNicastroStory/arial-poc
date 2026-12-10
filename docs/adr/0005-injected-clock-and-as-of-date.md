# ADR-005: Injected clock and a configured as-of date

- Status: Accepted
- Date: 2026-12-10
- Deciders: ARIAL POC team

## Context and problem

Every figure that depends on today (days past due, journey stage, payoff) must match the spec on any day the demo is run, and tests must not change result with the calendar.

## Options considered

- Read the system clock
- Inject the date through a port

## Decision

Code asks a `Clock` port for today's date. `ConfiguredClock` returns `ARIAL_AS_OF_DATE` (default 2026-12-15). Domain and application code never call `date.today()` or `datetime.now()`. Demo mode will add an as-of control in F1.

## Consequences

- Results are reproducible in tests and in the demo.
- Time travel in the demo is a configuration change, not a code change.
- Ruff's DTZ rules and review guard against direct clock calls.
