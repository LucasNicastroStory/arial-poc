"""Every route as every role and as no user (FR-903, FR-905; F1 SC-005, F2 SC-007)."""

from __future__ import annotations

import uuid

import pytest

from arial.application.permissions import ALL_ROLES, ROLE_ACTIONS, Action
from tests.integration.conftest import Api

pytestmark = pytest.mark.integration

U = str(uuid.uuid4())
ROLE_USER = {
    "ops_analyst": "u-ops-01",
    "rm": "u-rm-01",
    "collections": "u-col-01",
    "credit_officer": "u-co-01",
    "auditor": "u-aud-01",
}
# (method, path, action, json body). Action None means any signed-in user.
ROUTES: list[tuple[str, str, Action | None, dict[str, object] | None]] = [
    ("get", "/intake-queue", Action.INTAKE_READ, None),
    ("post", "/intake-queue/Z/start", Action.INTAKE_WRITE, None),
    ("post", "/intakes", Action.INTAKE_WRITE, None),
    ("get", f"/intakes/{U}", Action.INTAKE_READ, None),
    ("post", f"/intakes/{U}/documents", Action.INTAKE_WRITE, None),
    ("post", f"/intakes/{U}/submit", Action.INTAKE_WRITE, None),
    ("post", f"/intakes/{U}/retry", Action.INTAKE_WRITE, None),
    ("post", f"/intakes/{U}/late-files", Action.INTAKE_WRITE, None),
    ("patch", f"/intakes/{U}/documents/{U}", Action.INTAKE_WRITE, {"doc_type": "OTHER"}),
    ("get", f"/intakes/{U}/fields", Action.INTAKE_READ, None),
    ("post", f"/intakes/{U}/flags/{U}/resolve", Action.INTAKE_WRITE, {"action": "CONFIRM"}),
    ("post", f"/intakes/{U}/activate", Action.INTAKE_WRITE, None),
    ("post", f"/intakes/{U}/decline", Action.INTAKE_WRITE, {"reason": "not ours"}),
    ("get", f"/documents/{U}/file", Action.LOAN_READ, None),
    ("get", f"/documents/{U}/pages/1", Action.LOAN_READ, None),
    ("get", "/loans", Action.LOAN_READ, None),
    ("get", f"/loans/{U}", Action.LOAN_READ, None),
    ("get", f"/loans/{U}/schedule", Action.LOAN_READ, None),
    ("get", f"/loans/{U}/schedule.csv", Action.LOAN_READ, None),
    ("get", f"/loans/{U}/payments", Action.LOAN_READ, None),
    ("get", f"/loans/{U}/payoff", Action.LOAN_READ, None),
    ("get", f"/loans/{U}/brief", Action.LOAN_READ, None),
    ("get", f"/loans/{U}/contacts", Action.LOAN_READ, None),
    ("post", f"/loans/{U}/contacts", Action.CONTACT_EDIT, {"role": "BANK_RM", "name": "X"}),
    ("patch", f"/loans/{U}/contacts/{U}", Action.CONTACT_EDIT, {"phone": "1"}),
    ("get", "/alerts", Action.WORK_QUEUE, None),
    ("get", f"/loans/{U}/alerts", Action.LOAN_READ, None),
    ("post", "/alerts/evaluate", Action.ALERT_EVALUATE, None),
    ("post", f"/alerts/{U}/snooze", Action.ALERT_ACT, {"until": "2026-12-20", "reason": "abc"}),
    ("post", f"/alerts/{U}/dismiss", Action.ALERT_ACT, {"reason": "abc"}),
    ("post", f"/loans/{U}/outreach/drafts", Action.OUTREACH, {"contact_id": U}),
    ("get", f"/outreach/{U}", Action.OUTREACH, None),
    ("patch", f"/outreach/{U}", Action.OUTREACH, {"confirm": []}),
    ("post", f"/outreach/{U}/send", Action.OUTREACH, None),
    ("post", f"/loans/{U}/calls", Action.OUTREACH, {"outcome": "REACHED"}),
    ("get", f"/loans/{U}/communications", Action.LOAN_READ, None),
    ("get", f"/loans/{U}/timeline", Action.LOAN_READ, None),
    ("get", f"/loans/{U}/audit", Action.AUDIT_READ, None),
    ("get", f"/loans/{U}/audit/export", Action.AUDIT_READ, None),
    ("get", f"/loans/{U}/default-cases/preview", Action.LOAN_READ, None),
    ("post", f"/loans/{U}/default-cases", Action.DEFAULT_INITIATE, {"reason": "abcdef"}),
    ("get", "/default-cases", Action.LOAN_READ, None),
    ("get", f"/default-cases/{U}", Action.LOAN_READ, None),
    ("post", f"/default-cases/{U}/withdraw", Action.DEFAULT_INITIATE, {"reason": "abc"}),
    (
        "post",
        f"/default-cases/{U}/decision",
        Action.DEFAULT_DECIDE,
        {"decision": "APPROVE", "reason": ""},
    ),
    (
        "post",
        f"/default-cases/{U}/notice-sent",
        Action.DEFAULT_INITIATE,
        {"method": "Courier", "sent_on": "2026-12-15"},
    ),
    ("put", "/system/as-of", Action.AS_OF_WRITE, {"as_of": "2026-12-15"}),
    ("get", "/me", None, None),
]


def call(api: Api, method: str, path: str, body: dict[str, object] | None) -> int:
    fn = getattr(api, method)
    status: int = (fn(path, json=body) if body is not None else fn(path)).status_code
    return status


@pytest.mark.parametrize(("method", "path", "action", "body"), ROUTES)
def test_route_permissions(
    api: Api, method: str, path: str, action: Action | None, body: dict[str, object] | None
) -> None:
    allowed_roles = ALL_ROLES if action is None else ROLE_ACTIONS[action]
    for role, user in ROLE_USER.items():
        status = call(api.as_(user), method, path, body)
        if role in allowed_roles:
            assert status not in (401, 403), (role, method, path, status)
        else:
            assert status == 403, (role, method, path, status)
    assert call(api.as_(""), method, path, body) == 401
    assert call(api.as_("u-nobody"), method, path, body) == 401


def test_every_api_route_is_in_the_matrix(api: Api) -> None:
    def template(path: str) -> str:
        return "/".join(
            "{}" if part == U or part in ("Z", "1") else part for part in path.split("/")
        )

    schema = api.client.get("/api/v1/openapi.json").json()
    documented = {
        (
            method,
            "/".join(
                "{}" if p.startswith("{") else p for p in path.removeprefix("/api/v1").split("/")
            ),
        )
        for path, ops in schema["paths"].items()
        for method in ops
    }
    public = {("get", "/health"), ("get", "/users"), ("get", "/system/as-of")}
    listed = {(m, template(p)) for m, p, _, _ in ROUTES}
    assert documented - public == listed


def test_ops_analyst_is_the_only_intake_role() -> None:
    assert ROLE_ACTIONS[Action.INTAKE_WRITE] == {"ops_analyst"}
    assert ROLE_ACTIONS[Action.DEFAULT_INITIATE] == {"collections"}
    assert ROLE_ACTIONS[Action.DEFAULT_DECIDE] == {"credit_officer"}
    assert ROLE_ACTIONS[Action.AUDIT_READ] == {"credit_officer", "auditor"}
