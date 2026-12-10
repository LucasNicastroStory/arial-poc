# Quickstart validation: F4

After `make reset` (as-of 15 Dec 2026, recorded mode).

1. As Tomas Herrera (collections) open **My work**, then Loan B from its AL-06: Default review, 105 DPD, total past due 161,364.38, four prior contacts on the **Timeline** (demo step 12).
2. **Default** tab: eligible; installments #15 to #18, late charges 11,257.98, total 161,364.38, 10-day cure period, 13.10% default rate, borrower notice address, copy to the guarantor, and the draft notice. Enter a reason and **Initiate default** (step 13). The case is Pending approval and the initiator has no Approve button.
3. As Priya Raman (credit officer) open **My work**: Loan H and Loan B are pending. Open Loan B's case and **Approve default** (step 14): In default, notice dated 15 Dec 2026 and signed by Priya Raman, PDF in **Documents**, AL-06 superseded, AL-10 open and due 17 Dec 2026.
4. As Tomas Herrera, on AL-10 **Open default case**, mark the notice sent by certified mail on 15 Dec 2026 (step 15): AL-10 is actioned.
5. As Samuel Achterberg (auditor) open Loan B's **Audit** tab and **Export JSON** (step 17).
6. Loan G (Delinquent) is not eligible. On Loan H a credit officer can reject with a reason, which returns it to Default review.

## Results, 2026-12-10

Fresh reset, recorded mode, checked through the API with a script and in the browser with
Playwright. **28 of 28 checks passed.**

| Section | Passed | Checks |
|---|---|---|
| 1 Seeded cases | 3 of 3 | H pending since 11 Dec 2026 by Tomas Herrera; I approved 5 Aug 2026 by Priya Raman with the notice sent 6 Aug by certified mail; the credit officer's queue starts with H only |
| 2 Demo steps 12 and 13 (evidence) | 5 of 5 | B eligible at 105 DPD; installments 15 to 18, 150,106.40, 11,257.98, 161,364.38; 10-day cure, 13.10%, notice address and guarantor copy; four prior contacts; G refused |
| 3 Demo step 13 (initiate) | 4 of 4 | RM cannot initiate; case pending, stage Default pending approval, AL-06 still open; second initiation refused; initiator and auditor cannot decide |
| 4 Demo step 14 (approve) | 7 of 7 | queue is H then B; approved and In default, dated and signed; idempotent replay and no-op, reject after approval refused; AL-06 superseded and AL-10 due 17 Dec 2026; PDF in Documents; every BR-404 element in the PDF; the footer on both pages and no draft mark |
| 5 Demo step 15 (notice sent) | 3 of 3 | refused before approval; certified mail on 15 Dec 2026 actions AL-10; repeat is a no-op and a different method is refused |
| 6 Demo step 17 (audit) | 2 of 2 | activation, initiation, approval, superseded, AL-10 opened and actioned, notice sent, in order; export downloads |
| 7 Reject and withdraw | 3 of 3 | reject needs a reason; rejected H returns to Default review and is eligible again; only the initiator can withdraw |
| 8 Timing | 1 of 1 | preview 14 ms; approval including the PDF 492 ms |

Automated: backend 402 tests (overall coverage 91.7%, domain 96%), frontend 29 unit tests,
Playwright 15 of 15 on a fresh reset (axe on the Default tab, the credit officer's My Work, the
case page and the notice-sent form).

The full demo script (SC-005) runs unattended across the Playwright specs, in file order: step 1
`loan360.spec.ts`; steps 2 to 5 `intake-c.spec.ts`; steps 6, 9 to 11 and 16 `outreach.spec.ts`;
steps 7 and 8 `loan360.spec.ts`; steps 12 to 15 and 17 `steps-12-17-default.spec.ts`; steps 18
and 19 `intake-m-n.spec.ts`.

## Traceability

| ID | Tests |
|---|---|
| BR-401, FR-401 | `unit/domain/test_default.py::test_eligibility`, `integration/test_default.py::test_only_default_review_loans_without_a_live_case_are_eligible` |
| FR-402, US-19 | `test_default.py::test_preview_for_b_has_the_section_6_2_values`, `unit/domain/test_default.py::test_loan_b_evidence_matches_section_6_2`, `steps-12-17-default.spec.ts` |
| FR-403, BR-404, SC-003 | `unit/domain/test_default.py::test_notice_carries_every_br_404_element`, `test_default.py::test_approval_moves_to_in_default_with_a_notice_and_alerts` (PDF text and footer per page) |
| FR-404, BR-402, SC-002 | `test_default.py::test_initiate_then_the_initiator_cannot_decide`, `::test_service_refuses_a_decision_by_the_initiator`, `test_permissions.py` (every route, every role), `DefaultCasePage.test.tsx` |
| FR-405, FR-406, BR-405 | `test_default.py::test_approval_moves_to_in_default_with_a_notice_and_alerts`, `::test_reject_returns_the_loan_to_default_review`, `unit/domain/test_alerts_golden.py` |
| BR-403, FR-408, SC-004 | `test_default.py::test_approval_…` (same key replays), `::test_reject_…` (approve after reject refused), `::test_withdraw_by_the_initiator_only`, `::test_mark_notice_sent_actions_al10` |
| FR-407, AL-10 | `test_default.py::test_mark_notice_sent_actions_al10`, `DefaultCasePage.test.tsx`, `steps-12-17-default.spec.ts` |
| US-20 (queue) | `test_default.py::test_initiate_then_the_initiator_cannot_decide` (H then B), `DefaultCasePage.test.tsx` (My Work), `steps-12-17-default.spec.ts` |
| Seeded H and I | `test_default.py::test_seeded_cases_h_pending_and_i_approved_with_notice_sent` |
| SC-001, SC-005 | `steps-12-17-default.spec.ts` with the specs listed above |
