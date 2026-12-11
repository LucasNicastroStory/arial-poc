"""Contacts: list, add, edit with the original kept and audited (US-08, FR-204, SC-007)."""

from __future__ import annotations

import pytest
from sqlalchemy import Engine

from arial.bootstrap import Container
from arial.seed.portfolio import seed_portfolio
from tests.integration.conftest import Api
from tests.integration.test_loan360 import loan_id

pytestmark = pytest.mark.integration


@pytest.fixture
def loan_a(api: Api, clean_db: Engine, container: Container) -> str:
    seed_portfolio(clean_db, container)
    return loan_id(api, "4100-0231")


def test_loan_a_contacts_have_sources_and_notice_labels(api: Api, loan_a: str) -> None:
    contacts = api.get(f"/loans/{loan_a}/contacts").json()
    names = {(c["role"], c["name"]) for c in contacts}
    assert ("BORROWER_PRIMARY", "Elena Vasquez") in names
    assert ("INSURANCE_AGENT", "Kyle Brandt") in names
    assert ("BANK_RM", "Dana Whitfield") in names
    notice = [c for c in contacts if c["is_notice"]]
    assert notice and all(c["role"].startswith("NOTICE_") for c in notice)
    assert all(
        c["sources"] for c in contacts if c["origin"] == "EXTRACTED" and c["role"] != "BANK_RM"
    )


def test_edit_keeps_original_and_is_audited(api: Api, loan_a: str) -> None:
    elena = next(
        c for c in api.get(f"/loans/{loan_a}/contacts").json() if c["name"] == "Elena Vasquez"
    )
    r = api.as_("u-rm-01").patch(
        f"/loans/{loan_a}/contacts/{elena['id']}", json={"phone": "(480) 555-0199"}
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["phone"] == "(480) 555-0199" and body["updated_by"] == "u-rm-01"
    assert body["original"]["phone"] == elena["phone"]
    again = api.as_("u-col-01").patch(
        f"/loans/{loan_a}/contacts/{elena['id']}", json={"phone": "(480) 555-0100"}
    )
    assert again.json()["original"]["phone"] == elena["phone"]  # first original is kept
    events = api.as_("u-aud-01").get(f"/loans/{loan_a}/audit").json()
    updates = [e for e in events if e["action"] == "CONTACT_UPDATED"]
    assert [(e["actor_id"], e["before"], e["after"]) for e in updates] == [
        ("u-rm-01", {"phone": elena["phone"]}, {"phone": "(480) 555-0199"}),
        ("u-col-01", {"phone": "(480) 555-0199"}, {"phone": "(480) 555-0100"}),
    ]


def test_add_contact(api: Api, loan_a: str) -> None:
    r = api.as_("u-col-01").post(
        f"/loans/{loan_a}/contacts",
        json={
            "role": "BORROWER_SECONDARY",
            "name": "Rosa Imari",
            "title": "Controller",
            "email": "rosa.imari@copperline.example",
        },
    )
    assert r.status_code == 201, r.text
    assert r.json()["origin"] == "USER" and r.json()["original"] is None
    events = api.as_("u-aud-01").get(f"/loans/{loan_a}/audit").json()
    assert any(e["action"] == "CONTACT_ADDED" and e["actor_id"] == "u-col-01" for e in events)


@pytest.mark.parametrize(
    "body",
    [
        {"role": "BANK_RM", "name": "X", "email": "x@real-bank.com"},
        {"role": "FRIEND", "name": "X"},
        {"role": "BANK_RM"},
    ],
)
def test_invalid_contacts_are_refused(api: Api, loan_a: str, body: dict[str, str]) -> None:
    assert api.post(f"/loans/{loan_a}/contacts", json=body).status_code == 422


def test_viewers_cannot_edit(api: Api, loan_a: str) -> None:
    contact = api.get(f"/loans/{loan_a}/contacts").json()[0]
    for user in ("u-co-01", "u-aud-01"):
        r = api.as_(user).patch(f"/loans/{loan_a}/contacts/{contact['id']}", json={"phone": "1"})
        assert r.status_code == 403
