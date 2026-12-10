## What and why

<!-- One or two sentences. Link the spec: specs/NNN-feature/spec.md -->

**Spec and tasks:** <!-- e.g. specs/002-intake/spec.md, T012 to T018 -->
**Requirements covered:** <!-- e.g. FR-101, BR-201, US-21 -->

## Tests added

<!-- Unit, integration, contract or e2e tests, and what they prove -->

## Screenshots (UI changes)

## Checklist (05 section 4)

- [ ] Requirement IDs (FR, BR, US) listed and covered by tests
- [ ] No floats for money. No direct calls to `date.today()` or `datetime.now()` in `domain/` or `application/`
- [ ] Audit events written for every new state change
- [ ] Permissions enforced in the API for any new endpoint
- [ ] Prompt changes bump the prompt version
- [ ] Docs and ADRs updated where behaviour or architecture changed
- [ ] Synthetic data only: tax IDs start `00-`, emails end `.example`
