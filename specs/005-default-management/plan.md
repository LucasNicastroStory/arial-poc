# Implementation Plan: F4 Default Management

**Branch**: `005-default-management` | **Date**: 2026-12-10 | **Spec**: [spec.md](./spec.md)

## Summary

- `domain/default.py` (pure): eligibility (BR-401), the evidence from the F2 snapshot and the
  loan's notice contacts (FR-402), and the notice of default with every BR-404 element. Golden
  test against 04 section 6.2 for Loan B.
- `domain/alerts.py`: once a case is approved, AL-03 to AL-06 and AL-09 no longer fire; AL-10
  fires until the notice is marked sent (BR-405). The F3 golden test still passes for all sixteen
  loans.
- `application/default_service.py`: preview, initiate (stores the evidence with the case),
  withdraw (initiator only), decide (credit officer, never the initiator: BR-402), mark notice
  sent. Only a pending case changes (BR-403); repeating the state a case is in returns it. On
  approval the figures are recomputed as of the approval date, the notice is rendered to PDF and
  stored as a `NOTICE_OF_DEFAULT` document, and alerts are re-evaluated with the delinquency
  rules superseded. Every transition is audited.
- `adapters/documents/notice.py`: Jinja2 template to HTML, WeasyPrint to PDF, behind a new
  `NoticeRenderer` port. The synthetic-template footer is a running page footer, so it is on
  every page.
- Web: Default tab on Loan 360 (eligibility, evidence, draft notice, initiate), the default case
  page (evidence, notice, approve or reject, withdraw, mark sent, download), the credit officer's
  My Work, an "Open default case" link on AL-10, and audit labels for F3 and F4 actions.

## Technical Context

No new runtime dependencies: Jinja2 and WeasyPrint are already used by the F0 PDF generator.
Migration `0005_default`: `default_cases.evidence` (jsonb), `default_cases.notice_document_id`,
`documents.intake_id` nullable, `NOTICE_OF_DEFAULT` added to the document type check.

## Constitution Check

| Principle | How F4 complies | Status |
|---|---|---|
| I. People decide, agents prepare | No agent takes part. A collections specialist initiates and a different credit officer decides | Pass |
| II. Deterministic numbers | Evidence and notice figures come from the pure F2 snapshot as of a date | Pass |
| III. Time is an input | The notice is as of the approval date; the preview is as of the current as-of date | Pass |
| IV. Everything is traceable | Initiation, withdrawal, decision, notice storage and notice sent are audited; the evidence at initiation is stored with the case | Pass |
| V. Uncertainty is surfaced | A missing notice address shows "Address on file" and is visible in the evidence before initiation | Pass |
| VI. Generated text is checked against facts | The notice is a fixed template filled with computed values only; no generated text | Pass |
| VII. Synthetic data and safe outputs | Every page of the notice carries "SYNTHETIC TEMPLATE. NOT LEGAL ADVICE. FOR DEMONSTRATION ONLY" | Pass |
| VIII. Integration through ports | `NoticeRenderer`, `DocumentStore`, `Clock`, `ServicingLedger` | Pass |
| IX. Least privilege | `DEFAULT_INITIATE` for collections, `DEFAULT_DECIDE` for credit officers; maker-checker enforced in the service as well | Pass |
