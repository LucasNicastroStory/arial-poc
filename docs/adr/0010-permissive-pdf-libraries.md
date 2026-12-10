# ADR-010: Permissive PDF libraries (pdfplumber and pypdfium2 instead of PyMuPDF)

- Status: Accepted
- Date: 2026-12-10
- Deciders: ARIAL POC team

## Context and problem

The architecture input named PyMuPDF for rendering pages and locating text. PyMuPDF is licensed under AGPL-3.0 (or a commercial licence). Shipping it in a repository handed to a bank would put AGPL obligations on the client.

## Options considered

- PyMuPDF (AGPL-3.0)
- pdfplumber (MIT) and pypdfium2 (Apache-2.0 / BSD-3-Clause)

## Decision

Use pdfplumber for text and word positions and pypdfium2 for page rendering. No AGPL dependency is allowed; dependency review checks licences.

## Consequences

- Same capabilities for this POC: text with positions for highlights, and page images.
- pdfplumber is slower than PyMuPDF on large files, which does not matter at POC volumes.
- Recorded in plan.md Complexity Tracking for F0.
