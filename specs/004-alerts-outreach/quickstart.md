# Quickstart validation: F3

After `make reset` (as-of 15 Dec 2026, recorded mode), with Loan C activated (F1 steps 2 to 5).

1. As Dana Whitfield (RM) open **My work**: Loan C's AL-03 and AL-07 and Loan A's AL-08 are listed with why and what to do (demo step 6).
2. On AL-03 **Reach out** to Hannah Okafor: the draft cites 9,319.66 due 1 Dec 2026 and the 465.98 late charge; the fact check is green; **Send** (step 9).
3. Mail catcher (<http://localhost:8025>): the email is there. AL-03 is **Actioned**; the email is on the timeline (step 10).
4. On AL-07 **Log call**: Reached, "Wants to discuss renewal in January" (step 11).
5. Edit a draft to say 9,500.00: it is marked and Send is disabled until you fix it or confirm it.
6. As Tomas Herrera (collections): AL-06 for B and H first (Critical), then AL-04 (G), AL-05 and AL-09 (K). Critical alerts can be snoozed for 7 days at most and not dismissed.
7. Set the as-of date to 12 Jan 2027: Loan C is Delinquent with AL-04; AL-03 is superseded if it was still open (step 16). Set it back.

## Results, 2026-12-10

Fresh reset, recorded mode, Loan C activated through the API. **18 of 18 checks passed**, including the email arriving in the mail catcher.

| Section | Passed | Checks |
|---|---|---|
| 1 Seeded alerts | 3 of 3 | open alerts equal the fixture for the ten seeded loans; re-evaluating twice creates no duplicates; Loan B stage history equals the fixture |
| 2 Demo step 6 | 3 of 3 | RM My Work has C AL-03, C AL-07, A AL-08; sorted by severity then due; collections queue starts with the two CRITICAL AL-06 |
| 3 Demo steps 9 and 10 | 5 of 5 | draft cites 9,319.66, 1 Dec 2026, 465.98; fact check green; email in the mail catcher to Hannah; AL-03 actioned with the outreach link; email on the timeline; edited 9,500.00 is marked and blocks send |
| 4 Demo step 11 | 1 of 1 | call logged and on the timeline |
| 5 Snooze and dismiss | 3 of 3 | critical cannot be dismissed; critical snooze over 7 days refused; RM cannot snooze a collections alert |
| 6 Demo step 16 | 3 of 3 | Loan C delinquent with AL-04 open; AL-07 stays (actioned); Loan A stays performing; as-of restored |

Automated: backend 372 tests (domain coverage 96%), frontend 25 unit tests, Playwright 14 of 14 (with axe on My Work, the composer and the timeline).

## Traceability

| ID | Tests |
|---|---|
| BR-302 (AL-01 to AL-10) | `unit/domain/test_alerts_golden.py` (sixteen loans), `integration/test_alerts.py::test_seeded_alerts_match_the_fixture` |
| BR-303, FR-304 | `test_alerts.py::test_re_evaluation_never_duplicates`, `::test_time_travel_supersedes_and_reopens` |
| BR-304, US-18, FR-310 | `test_alerts.py::test_snooze_and_dismiss_rules`, `outreach.spec.ts` |
| FR-303 | `test_alerts.py` (seed, evaluate, as-of), `test_audit_timeline.py` (on activation) |
| US-15, FR-305 | `test_alerts.py::test_work_queues_by_role_sorted_by_severity_then_due`, `MyWorkPage.test.tsx`, `outreach.spec.ts` |
| US-16, FR-306, FR-307, BR-305 | `test_outreach.py::test_reach_out_on_al03_sends_and_actions`, `::test_unmatched_values_block_send_until_fixed_or_confirmed`, `unit/domain/test_brief.py`, `MyWorkPage.test.tsx`, `outreach.spec.ts` (mail catcher) |
| FR-311, BR-306 | `test_outreach.py::test_recipients_and_roles`, the `communications_to_synthetic` constraint |
| US-17, FR-309, AL-09 | `test_outreach.py::test_calls_promises_and_broken_promise`, `outreach.spec.ts` |
| US-14, FR-301, FR-302, FR-308 | `test_outreach.py::test_timeline_and_last_contact_for_loan_b`, `unit/domain/test_servicing_golden.py` (history), `outreach.spec.ts` |
