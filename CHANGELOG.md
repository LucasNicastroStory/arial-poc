# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.1.0] - 2026-12-10

F0 Repository foundation (`specs/001-repo-foundation/`).

### Added

- `make demo` starts PostgreSQL, the API, the web app and the Mailpit mail catcher, applies
  migrations and loads the five seed users. `make stop`, `make reset` and `make seed` manage it.
- Shell page showing each component's health, the as-of date (15 Dec 2026) and the seed users.
- API: `GET /api/v1/health`, `GET /api/v1/system/as-of`, `GET /api/v1/users`.
- Settings from environment variables that stop start-up on invalid values and refuse a non-local
  mail host in demo and dev.
- Synthetic PDF generator and the 94 generated loan documents for loans A to P, each checked so
  every recorded source text is on its recorded page.
- CI (`ci.yml`, `e2e.yml`, `codeql.yml`), Dependabot, pre-commit with gitleaks, and checks that
  seed data matches the fixtures and stays synthetic.
- README, CONTRIBUTING, demo runbook, architecture document and ADR-001 to ADR-010.
