"""Portfolio, Loan 360, schedule, payments and payoff through the API (F2 US2 to US7)."""

from __future__ import annotations

import csv
import io
from typing import Any

import pytest
from sqlalchemy import Engine

from arial.bootstrap import Container
from arial.seed.portfolio import seed_portfolio
from tests.fixtures_support import expected_schedule, expected_values
from tests.integration.conftest import Api
from tests.integration.test_activation import resolve_c

pytestmark = pytest.mark.integration
EXPECTED = expected_values()
ALL_STAGES = {
    "PAID_OFF",
    "IN_DEFAULT",
    "DEFAULT_PENDING_APPROVAL",
    "DEFAULT_REVIEW",
    "DELINQUENT",
    "EARLY_DELINQUENCY",
    "MATURING",
    "ONBOARDING",
    "PERFORMING",
}


@pytest.fixture
def seeded(api: Api, clean_db: Engine, container: Container) -> Api:
    result = seed_portfolio(clean_db, container)
    assert result.failed == [] and result.cases == ["H", "I"]
    return api


def loan_id(api: Api, number: str) -> str:
    rows = api.get("/loans").json()["rows"]
    return str(next(r["id"] for r in rows if r["loan_number"] == number))


def numbers(body: dict[str, Any]) -> list[str]:
    return [r["loan_number"] for r in body["rows"]]


def test_portfolio_columns_filters_and_sorting(seeded: Api) -> None:
    body = seeded.get("/loans").json()
    assert body["as_of"] == "2026-12-15" and body["queue_waiting"] == 6
    rows = body["rows"]
    assert len(rows) == 10 and {r["stage"] for r in rows} == ALL_STAGES
    by_number = {r["loan_number"]: r for r in rows}
    for key in "ABDEFGHIJK":
        e = EXPECTED[key]
        r = by_number[e["loanNumber"]]
        assert (r["stage"], r["dpd"], r["outstanding_principal"], r["total_past_due"]) == (
            e["stage"],
            e["dpd"],
            e["outstanding"],
            e["totalPastDue"],
        ), key
        assert r["next_due_date"] == (e["next"]["due"] if e["next"] else None)
        assert r["rm"]["name"] and r["open_alerts"] == len(e["alerts"])
    assert sorted(numbers(seeded.get("/loans?stage=DELINQUENT").json())) == [
        "4100-0264",
        "4100-0333",
    ]
    assert numbers(seeded.get("/loans?sort=dpd&order=desc").json())[0] == "4100-0141"
    two = seeded.get("/loans?stage=IN_DEFAULT&stage=PAID_OFF").json()
    assert sorted(numbers(two)) == ["4100-0022", "4100-0141"]
    rm = rows[0]["rm"]["id"]
    assert all(r["rm"]["id"] == rm for r in seeded.get(f"/loans?rm={rm}").json()["rows"])
    assert len(seeded.get("/loans?has_alerts=false").json()["rows"]) == 2  # F and J
    assert seeded.get("/loans?sort=colour").status_code == 422
    assert seeded.get("/loans?stage=HAPPY").status_code == 422


def test_loan_a_key_figures_and_sourced_panels(seeded: Api) -> None:
    lid = loan_id(seeded, "4100-0231")
    body = seeded.get(f"/loans/{lid}").json()
    f = body["figures"]
    assert body["stage"] == "PERFORMING" and body["dpd"] == 0 and body["as_of"] == "2026-12-15"
    assert body["rm"] == {"id": "u-rm-01", "name": "Dana Whitfield"}
    assert (f["original_principal"], f["outstanding_principal"], f["principal_repaid"]) == (
        "6000000.00",
        "4047117.99",
        "1952882.01",
    )
    assert (f["pct_repaid"], f["interest_paid"], f["payoff"]) == (
        "32.55",
        "676473.73",
        "4058528.55",
    )
    assert f["next_installment"] == {
        "number": 23,
        "due_date": "2027-01-01",
        "payment": "119516.17",
        "interest": "24451.34",
        "principal": "95064.83",
        "interest_pct": "20.46",
        "principal_pct": "79.54",
    }
    assert (f["days_to_maturity"], f["default_rate"], f["balloon"]) == (1144, "11.25", None)
    assert f["last_contact"] is None and body["ledger_found"] and body["data_issues"] == []
    panels = {p["id"]: p for p in body["panels"]}
    assert {"terms", "borrower", "collateral", "insurance", "covenants", "prepayment"} <= set(
        panels
    )
    assert len(panels["terms"]["items"]) == 21
    items = [i for p in body["panels"] for i in p["items"]]
    assert items and all(i["source"]["page"] >= 1 and i["source"]["source_text"] for i in items)
    expiry = next(i for i in panels["insurance"]["items"] if i["key"] == "expiry_date")
    assert expiry["value"] == "2027-01-10"
    assert seeded.get(f"/documents/{expiry['source']['document_id']}/file").status_code == 200


def test_schedule_payments_payoff_and_csv(seeded: Api) -> None:
    a = loan_id(seeded, "4100-0231")
    payoff = seeded.get(f"/loans/{a}/payoff").json()
    assert (
        payoff["outstanding_principal"],
        payoff["unpaid_scheduled_interest"],
        payoff["per_diem"],
        payoff["days_accrued"],
        payoff["accrued_interest"],
        payoff["unpaid_late_charges"],
        payoff["total"],
    ) == ("4047117.99", "0.00", "815.04", 14, "11410.56", "0.00", "4058528.55")
    assert payoff["label"] == "Estimate. Confirm with the servicing system before quoting."

    b = loan_id(seeded, "4100-0388")
    pay = seeded.get(f"/loans/{b}/payments").json()
    assert pay["late_summary"] == {
        "late_installments_12m": 6,
        "assessed": "11257.98",
        "paid": "0.00",
        "unpaid": "11257.98",
    }
    assert pay["past_due"]["installments"] == [15, 16, 17, 18]
    assert (pay["past_due"]["installment_amount"], pay["past_due"]["total"]) == (
        "150106.40",
        "161364.38",
    )
    assert pay["transactions"] and all(t["excess"] == "0.00" for t in pay["transactions"])

    sched = seeded.get(f"/loans/{b}/schedule").json()
    expected = expected_schedule("B")
    assert [(r["due_date"], r["payment"], r["closing_balance"]) for r in sched["rows"]] == [
        (e["due_date"], e["payment"], e["ending_balance"]) for e in expected
    ]
    assert sched["totals"] == {
        "interest": "752234.19",
        "principal": "2400000.00",
        "payments": "3152234.19",
    }
    assert {r["status"] for r in sched["rows"][14:18]} == {"PAST_DUE"}

    r = seeded.get(f"/loans/{b}/schedule.csv")
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/csv")
    assert "schedule_4100-0388_2026-12-15.csv" in r.headers["content-disposition"]
    lines = r.text.splitlines()
    rows = list(csv.DictReader(io.StringIO("\n".join(lines[1:]))))
    assert len(rows) == len(expected)
    assert [(x["due_date"], x["payment"]) for x in rows] == [
        (e["due_date"], e["payment"]) for e in expected
    ]
    assert rows[14]["status"] == "PAST_DUE"


def test_loan_c_demo_steps_7_and_8_and_time_travel(api: Api) -> None:
    iid = api.to_review("C")["id"]
    resolve_c(api, iid)
    loan = api.post(f"/intakes/{iid}/activate").json()
    assert loan["stage"] == "EARLY_DELINQUENCY" and loan["dpd"] == 14
    f = loan["figures"]
    assert (f["total_past_due"], f["payoff"], f["days_to_maturity"]) == (
        "9785.64",
        "1092849.63",
        76,
    )
    assert f["balloon"] == {"number": 60, "due_date": "2027-03-01", "amount": "1079183.97"}
    rows = {r["number"]: r for r in api.get(f"/loans/{loan['id']}/schedule").json()["rows"]}
    assert rows[50]["status"] == "PAID_LATE" and rows[50]["days_late"] > 10
    assert rows[57]["status"] == "PAST_DUE" and rows[60]["balloon"]
    assert api.put("/system/as-of", json={"as_of": "2027-01-12"}).status_code == 200
    later = api.get(f"/loans/{loan['id']}").json()
    assert later["stage"] == "DELINQUENT" and later["as_of"] == "2027-01-12"


def test_no_payment_data(api: Api, container: Container) -> None:
    container.ledger.get_transactions = lambda n: None  # type: ignore[method-assign,assignment]
    iid = api.to_review("L")["id"]
    loan = api.post(f"/intakes/{iid}/activate").json()
    assert loan["ledger_linked"] is False and loan["ledger_found"] is False
    pay = api.get(f"/loans/{loan['id']}/payments").json()
    assert pay["ledger_found"] is False and pay["transactions"] == []


def test_unknown_loan_is_404(api: Api) -> None:
    assert api.get("/loans/00000000-0000-0000-0000-000000000000").status_code == 404


def _brief_events(api: Api, lid: str) -> list[dict[str, Any]]:
    events = api.as_("u-aud-01").get(f"/loans/{lid}/audit").json()
    return [e for e in events if e["action"] == "BRIEF_GENERATED"]


def test_brief_is_sourced_cached_and_regenerated_on_as_of_change(seeded: Api) -> None:
    lid = loan_id(seeded, "4100-0388")
    brief = seeded.get(f"/loans/{lid}/brief").json()
    assert 5 <= len(brief["points"]) <= 8 and brief["dropped"] == 0
    assert brief["model_id"] == "template" and brief["prompt_version"] == "ag03-brief-v1"
    assert all(p["sources"] for p in brief["points"])
    text = " ".join(p["text"] for p in brief["points"])
    assert "161,364.38" in text and "Default review" in text
    docs = [s for p in brief["points"] for s in p["sources"] if s["kind"] == "document"]
    assert docs and all(s["document_id"] and s["page"] for s in docs)
    events = _brief_events(seeded, lid)
    assert len(events) == 1 and events[0]["actor_id"] == "AG-03"
    assert events[0]["model_id"] == "template"

    assert seeded.get(f"/loans/{lid}/brief").json()["generated_at"] == brief["generated_at"]
    assert len(_brief_events(seeded, lid)) == 1  # cached: no second run

    seeded.put("/system/as-of", json={"as_of": "2027-01-12"})
    later = seeded.get(f"/loans/{lid}/brief").json()
    assert later["as_of"] == "2027-01-12" and later["generated_at"] != brief["generated_at"]
    assert len(_brief_events(seeded, lid)) == 2


def test_brief_drops_points_with_invented_figures(seeded: Api, container: Container) -> None:
    from arial.adapters.llm.template import TemplateWriter
    from arial.application.ports import WrittenBrief
    from arial.domain.brief import BriefPoint, Facts

    class Inventive(TemplateWriter):
        def brief(self, facts: Facts) -> WrittenBrief:
            good = super().brief(facts)
            bad = BriefPoint("The borrower also owes 99,999.99 since 4 Jul 2026.", ("stage",))
            return WrittenBrief([bad, *good.points], "fake", "fake", "ag03-brief-v1")

    object.__setattr__(container, "writer", Inventive())
    lid = loan_id(seeded, "4100-0231")
    brief = seeded.get(f"/loans/{lid}/brief").json()
    assert brief["dropped"] == 1
    assert all("99,999.99" not in p["text"] for p in brief["points"])
    event = _brief_events(seeded, lid)[0]
    assert event["after"]["dropped"][0]["unmatched"] == ["99,999.99", "4 Jul 2026"]
