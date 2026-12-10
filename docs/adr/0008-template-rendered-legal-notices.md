# ADR-008: Template-rendered legal notices

- Status: Accepted
- Date: 2026-12-10
- Deciders: ARIAL POC team

## Context and problem

A notice of default carries legal weight. Its wording must be fixed and reviewed, not generated (Constitution Article 6.3).

## Options considered

- Have an agent draft the notice
- Render a fixed template with computed figures

## Decision

Notices are Jinja2 HTML templates rendered to PDF with WeasyPrint (from F4). Only computed facts are inserted; the wording does not change between loans. The same toolchain renders the synthetic loan documents in F0.

## Consequences

- Legal can review one template instead of every notice.
- Template changes need a CODEOWNERS review.
