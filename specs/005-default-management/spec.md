# Feature Specification: F4 Default Management

**Feature Branch**: `005-default-management`

**Created**: 2026-12-10

**Status**: Draft

**Input**: "F4 from `docs/spec-inputs/02-requirements.md`: US-19, US-20, FR-401 to FR-408 and BR-401 to BR-405. Acceptance examples: 04 section 6.2 (Loan B after approval), the seeded cases for Loans H and I, and demo steps 12 to 15. Builds on F3 (specs/004-alerts-outreach)."

## Context

When a loan reaches 90 days past due, collections may start a payment default. ARIAL assembles
the evidence, drafts the notice of default from a fixed template, and requires a second person, a
credit officer who did not initiate it, to approve or reject. Approval moves the loan to
`IN_DEFAULT`, stores the final notice as a PDF, supersedes the delinquency alerts and opens a
"Send notice of default" alert until collections marks the notice as sent. No agent takes part.

## Clarifications

### Session 2026-12-10

Answered from `docs/spec-inputs/` and the fixtures.

- Q: Which date is the notice date, and as of when are its figures? → A: The approval date is the as-of date when the credit officer approves; the figures are computed as of that date (BR-404). The preview before approval uses the current as-of date and is marked as a draft.
- Q: What does the credit officer see: the evidence at initiation, or recomputed? → A: Both. The evidence assembled at initiation is stored with the case ("the same evidence the initiator saw"); the approval screen also shows the figures as of today if they differ.
- Q: Where is the credit officer's queue? → A: My Work lists pending default cases for the credit officer (demo step 14: Loan H, seeded, and Loan B).
- Q: How does AL-10 close when the notice is marked sent? → A: It is actioned by the collections specialist who marked it, with the method and date.
- Q: Where is the notice stored? → A: As a document on the loan, type `NOTICE_OF_DEFAULT`, alongside the origination documents; it opens and downloads like them.
- Q: What makes a transition idempotent (FR-408)? → A: Every transition accepts an idempotency key, and repeating a transition the case is already in returns the case unchanged; a conflicting one (for example approving a rejected case) is refused.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Initiate default (US-19) (Priority: P1)

As a collections specialist, I want to initiate a default on a seriously delinquent loan, with the
evidence assembled for me, so that the decision is quick and well documented.

- "Initiate default" is available only when the loan meets BR-401.
- The form is pre-filled with: DPD, past-due installments with their due dates, amount past due, unpaid late charges, the payment-default cure period from the loan agreement, notice addresses for borrower and guarantors, and the default rate.
- I must enter an internal reason.
- ARIAL generates a draft notice of default from the fixed template (BR-404). I can preview it but not edit it.
- When I submit, then a default case is created with status `PENDING_APPROVAL` and the loan's journey stage becomes `DEFAULT_PENDING_APPROVAL`.
- I can withdraw my own pending case, with a reason.

**Acceptance Scenarios**:

1. **Given** Loan B (`DEFAULT_REVIEW`, 105 DPD), **When** collections opens Initiate default, **Then** the form shows installments 15 to 18 with their due dates, 150,106.40 past due, late charges 11,257.98, total 161,364.38, a 10-day cure period, the borrower notice address and the guarantor's address, and a default rate of 13.10% (demo step 13).
2. **Given** a reason, **When** collections submits, **Then** the case is `PENDING_APPROVAL`, the stage is `DEFAULT_PENDING_APPROVAL`, and AL-06 stays open.
3. **Given** Loan G (`DELINQUENT`), **Then** Initiate default is not available and the API refuses it.
4. **Given** a pending case, **When** its initiator withdraws it with a reason, **Then** it is `WITHDRAWN` and the stage returns to `DEFAULT_REVIEW`.

---

### User Story 2 - Approve or reject a default (US-20) (Priority: P1)

As a credit officer, I want to review a pending default and approve or reject it, so that no
default proceeds without a second person.

- I see the same evidence the initiator saw, the initiator's reason, and the notice preview.
- If I initiated the case, I cannot approve it (BR-402).
- When I approve, then: the case becomes `APPROVED`; the journey stage becomes `IN_DEFAULT`; the notice is finalised as a PDF and stored with the loan's documents; open delinquency alerts close as superseded; and a "Send notice of default" alert opens for collections (AL-10).
- When I reject, I must give a reason. The case becomes `REJECTED` and the journey stage returns to the stage BR-301 derives.
- A collections specialist can mark the notice as sent, with the method and the date. This closes AL-10.

**Acceptance Scenarios**:

1. **Given** the credit officer opens My Work, **Then** two pending cases are listed: Loan H (seeded) and Loan B (demo step 14).
2. **Given** Loan B's case, **When** the credit officer approves on 15 Dec 2026, **Then** the stage is `IN_DEFAULT`, the notice PDF is in Documents, AL-06 is `SUPERSEDED`, and AL-10 is open with a due date of 17 Dec 2026.
3. **Given** the notice, **Then** it lists installments 15 to 18, late charges of 11,257.98, a total past due of 161,364.38, a 10-day cure period and a 13.10% default rate, is addressed to the borrower notice address with a copy to the guarantor, is signed by Priya Raman, and every page carries the synthetic-template footer.
4. **Given** collections marks the notice sent by certified mail on 15 Dec 2026, **Then** AL-10 is actioned (demo step 15).
5. **Given** the approver is the initiator, or does not hold the credit officer role, **Then** approval is refused.

### Edge Cases

- A second initiation while a case is pending or approved is refused (BR-401).
- Only `PENDING_APPROVAL` can change (BR-403): approving a rejected case is refused; approving an approved case again with the same idempotency key returns it unchanged.
- Marking the notice sent before approval is refused.
- Withdrawal is only by the initiator.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-401**: MUST allow default initiation only when BR-401 holds
- **FR-402**: MUST pre-fill the default form with the evidence in US-19
- **FR-403**: MUST generate the notice of default from the fixed template in BR-404
- **FR-404**: MUST enforce maker-checker by BR-402
- **FR-405**: MUST apply the state changes in US-20 on approval and on rejection
- **FR-406**: MUST store the final notice as a PDF in the loan's documents
- **FR-407**: MUST let collections mark the notice as sent, with the method and the date
- **FR-408**: MUST make every default-case transition idempotent

### Business Rules

BR-401 to BR-405 as written in 02 section 12.5.

### Roles

| Action | Ops | RM | Collections | Credit officer | Auditor |
|---|---|---|---|---|---|
| View default cases and the notice | Yes | Yes | Yes | Yes | Yes |
| Initiate or withdraw (own) a default | | | Yes | | |
| Approve or reject a default (not own) | | | | Yes | |
| Mark a notice of default as sent | | | Yes | | |

### Key Entities

- **Default case** (from F2): status, reason, initiator and date, decision, approver and date, decision reason, the evidence at initiation, notice sent date and method, and the notice document.

## Success Criteria *(mandatory)*

- **SC-001**: Demo steps 12 to 15 can be performed with the values in 04 sections 6.2 and 8.
- **SC-002**: No case can be approved by its initiator or by any role other than credit officer, through any route.
- **SC-003**: The stored notice contains every BR-404 element and the footer on every page.
- **SC-004**: Repeating any transition with the same idempotency key changes nothing.
- **SC-005**: The full demo script, steps 1 to 19, runs unattended in the browser tests.
