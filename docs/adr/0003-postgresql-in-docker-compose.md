# ADR-003: PostgreSQL 16 in Docker Compose, with Alembic migrations

- Status: Accepted
- Date: 2026-12-10
- Deciders: ARIAL POC team

## Context and problem

The demo needs a real database that behaves like production (constraints, transactions, numeric types) and still starts with one command on a laptop.

## Options considered

- SQLite
- PostgreSQL in Docker Compose
- A hosted database

## Decision

PostgreSQL 16 (image pinned by digest) runs in Docker Compose with a named volume. Schema changes go through Alembic migrations, applied when the API container starts. The database port is published on `127.0.0.1:55432` only, for local tests.

## Consequences

- Matches the production target (Cloud SQL for PostgreSQL).
- `make reset` drops the volume for a clean start.
- CI checks every migration can upgrade, downgrade and upgrade again.
