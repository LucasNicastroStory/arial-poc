"""Fact check and template brief (FR-210; 03 section 6, rule 2; SC-006)."""

from __future__ import annotations

import datetime as dt
from decimal import Decimal

import pytest

from arial.domain.brief import BriefPoint, Fact, Facts, SourceRef, check_points, template_points
from arial.domain.factcheck import Allowed, amounts_in, dates_in, display_date, unmatched


def fig(key: str, value: str) -> Fact:
    return Fact(key, key, value, SourceRef("figure", f"figures.{key}", key))


FACTS = Facts(
    "4100-0117",
    "15 Dec 2026",
    (
        fig("borrower", "Verde Canyon Foods Co."),
        fig("loan_number", "4100-0117"),
        fig("original_principal", "1,250,000.00"),
        fig("annual_rate", "6.5%"),
        fig("outstanding_principal", "1,083,773.69"),
        fig("pct_repaid", "13.30%"),
        fig("maturity_date", "1 Mar 2027"),
        fig("days_to_maturity", "76"),
        fig("balloon_amount", "1,079,183.97"),
        fig("stage", "Early delinquency"),
        fig("dpd", "14"),
        fig("past_due_total", "9,785.64"),
        fig("past_due_installments", "9,319.66"),
        fig("unpaid_late_charges", "465.98"),
        fig("oldest_past_due", "1 Dec 2026"),
        fig("next_number", "58"),
        fig("next_amount", "9,319.66"),
        fig("next_due", "1 Jan 2027"),
        fig("payoff", "1,092,849.63"),
        fig("guarantors", "Okafor Family Holdings LLC"),
        fig("rm", "Dana Whitfield"),
        fig("ledger_found", "yes"),
        fig("attention_past_due", "1 installment past due since 1 Dec 2026"),
        fig("attention_maturity", "matures on 1 Mar 2027"),
    ),
)


def test_amounts_and_dates_are_found_in_any_format() -> None:
    text = "Pay $9,785.64 or 9785.64 by December 1, 2026, 2026-12-01 or 1 Dec 2026; rate 6.50%."
    assert [a.value for a in amounts_in(text)] == [Decimal("9785.64")] * 2
    assert {d.value for d in dates_in(text)} == {dt.date(2026, 12, 1)}
    assert len(dates_in(text)) == 3
    first = amounts_in(text)[0]
    assert text[first.start : first.end] == first.raw == "$9,785.64"
    assert display_date(dt.date(2027, 3, 1)) == "1 Mar 2027"


@pytest.mark.parametrize(
    ("text", "found"),
    [
        ("Due 1,234.56.", ["1,234.56"]),
        ("Due $ 1,234.56, then 120,000", ["$ 1,234.56", "120,000"]),
        ("Rates 13.10% and 6.50 % apply", []),
        ("Not money: 1,234.567, 1,23,456, 12.5, 1234, v1.2.3", []),
        ("Ref 01.12.2026 and 0.25", ["0.25"]),
    ],
)
def test_amount_edges(text: str, found: list[str]) -> None:
    assert [a.raw for a in amounts_in(text)] == found


def test_amount_scan_is_linear_on_hostile_input() -> None:
    import time

    hostile = "0" * 200_000 + "!" + " 1" * 100_000 + "%"
    t = time.perf_counter()
    assert amounts_in(hostile) == []
    assert time.perf_counter() - t < 1.0


def test_unmatched_values_are_reported() -> None:
    allowed = Allowed.from_texts(["9,785.64", "1 Dec 2026"])
    bad = unmatched(
        "Past due 9,785.64 since 1 Dec 2026; payoff 1,000,000.00 by 2 Jan 2027.", allowed
    )
    assert [b.raw for b in bad] == ["1,000,000.00", "2 Jan 2027"]


def test_template_brief_has_five_to_eight_sourced_points_that_pass() -> None:
    points = template_points(FACTS)
    kept, dropped = check_points(points, FACTS)
    assert 5 <= len(kept) <= 8 and dropped == []
    assert all(p.fact_keys for p in kept)
    text = " ".join(p.text for p in kept)
    assert "9,785.64" in text and "1,079,183.97" in text and "Okafor Family Holdings LLC" in text


@pytest.mark.parametrize(
    ("text", "reason"),
    [
        ("Payoff is 1,092,849.64.", "value not in the facts"),
        ("Matures on 2 Mar 2027.", "value not in the facts"),
    ],
)
def test_point_with_a_value_outside_the_facts_is_dropped(text: str, reason: str) -> None:
    kept, dropped = check_points([BriefPoint(text, ("payoff",))], FACTS)
    assert kept == [] and dropped[0].reason == reason


def test_point_without_a_known_source_is_dropped() -> None:
    kept, dropped = check_points([BriefPoint("All is well.", ("mood",))], FACTS)
    assert kept == [] and dropped[0].reason == "no source"


def test_at_most_eight_points() -> None:
    points = [BriefPoint(f"Point {i}.", ("stage",)) for i in range(10)]
    kept, dropped = check_points(points, FACTS)
    assert len(kept) == 8 and len(dropped) == 2


def test_digest_changes_with_the_facts() -> None:
    other = Facts(FACTS.loan_number, "12 Jan 2027", FACTS.items)
    assert FACTS.digest() != other.digest() and FACTS.digest() == FACTS.digest()
