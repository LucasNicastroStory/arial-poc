"""Who may do what (FR-903; specs/002-doc-intake-activation/contracts/permissions.md)."""

from __future__ import annotations

from enum import StrEnum


class Action(StrEnum):
    INTAKE_WRITE = "INTAKE_WRITE"
    INTAKE_READ = "INTAKE_READ"
    LOAN_READ = "LOAN_READ"
    AUDIT_READ = "AUDIT_READ"
    AS_OF_WRITE = "AS_OF_WRITE"
    CONTACT_EDIT = "CONTACT_EDIT"
    WORK_QUEUE = "WORK_QUEUE"
    ALERT_ACT = "ALERT_ACT"
    OUTREACH = "OUTREACH"
    ALERT_EVALUATE = "ALERT_EVALUATE"
    DEFAULT_INITIATE = "DEFAULT_INITIATE"
    DEFAULT_DECIDE = "DEFAULT_DECIDE"


ALL_ROLES = frozenset({"ops_analyst", "rm", "collections", "credit_officer", "auditor"})

ROLE_ACTIONS: dict[Action, frozenset[str]] = {
    Action.INTAKE_WRITE: frozenset({"ops_analyst"}),
    Action.INTAKE_READ: frozenset({"ops_analyst"}),
    Action.LOAN_READ: ALL_ROLES,
    Action.AUDIT_READ: frozenset({"credit_officer", "auditor"}),
    Action.AS_OF_WRITE: ALL_ROLES,
    Action.CONTACT_EDIT: frozenset({"ops_analyst", "rm", "collections"}),
    Action.WORK_QUEUE: frozenset({"rm", "collections"}),
    Action.ALERT_ACT: frozenset({"rm", "collections"}),  # and only the owner role (BR-304)
    Action.OUTREACH: frozenset({"rm", "collections"}),
    Action.ALERT_EVALUATE: ALL_ROLES,
    Action.DEFAULT_INITIATE: frozenset({"collections"}),  # initiate, withdraw own, mark sent
    Action.DEFAULT_DECIDE: frozenset({"credit_officer"}),  # approve or reject, never own (BR-402)
}


def allowed(role: str, action: Action) -> bool:
    return role in ROLE_ACTIONS[action]


def actions_for(role: str) -> list[str]:
    return sorted(a.value for a in Action if allowed(role, a))
