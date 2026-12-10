"""Per-loan audit timeline and export (US-05, FR-901, FR-902, SC-006)."""

from __future__ import annotations

import pytest

from tests.integration.conftest import Api
from tests.integration.test_activation import resolve_c

pytestmark = pytest.mark.integration


def test_loan_c_timeline_and_export(api: Api) -> None:
    iid = api.to_review("C")["id"]
    resolve_c(api, iid)
    loan = api.post(f"/intakes/{iid}/activate").json()
    auditor = api.as_("u-aud-01")
    events = auditor.get(f"/loans/{loan['id']}/audit").json()
    actions = [e["action"] for e in events]
    assert actions[0] == "INTAKE_STARTED"
    activated = actions.index("LOAN_ACTIVATED")
    assert set(actions[activated + 1 :]) == {"ALERT_OPENED"}  # AL-03 and AL-07 (F3)
    for expected in (
        "DOCUMENT_UPLOADED",
        "INTAKE_SUBMITTED",
        "DOCUMENT_CLASSIFIED",
        "INTAKE_INCOMPLETE",
        "LATE_FILES_ADDED",
        "FIELDS_EXTRACTED",
        "CHECKS_RUN",
        "FLAG_RESOLVED",
    ):
        assert expected in actions, expected
    assert [e["id"] for e in events] == sorted(e["id"] for e in events)
    agent = [e for e in events if e["actor_type"] == "AGENT"]
    assert {e["actor_id"] for e in agent} == {"AG-01", "AG-02"}
    assert all(e["model_id"] == "recorded" and e["model_version"] == "recorded" for e in agent)
    assert {e["prompt_version"] for e in agent} == {"ag01-classify-v1", "ag02-extract-v1"}
    accepted = next(
        e
        for e in events
        if e["action"] == "FLAG_RESOLVED" and e["after"]["resolution"] == "ACCEPTED"
    )
    assert accepted["actor_id"] == "u-ops-01"
    assert accepted["after"]["reason"] == "Same entity, trade name variant"
    export = auditor.get(f"/loans/{loan['id']}/audit/export")
    assert export.status_code == 200
    assert "attachment" in export.headers["content-disposition"]
    assert export.json() == events


@pytest.mark.parametrize("user", ["u-ops-01", "u-rm-01", "u-col-01"])
def test_other_roles_cannot_read_audit(api: Api, user: str) -> None:
    iid = api.to_review("L")["id"]
    loan = api.post(f"/intakes/{iid}/activate").json()
    assert api.as_(user).get(f"/loans/{loan['id']}/audit").status_code == 403
    assert api.as_("u-co-01").get(f"/loans/{loan['id']}/audit").status_code == 200
