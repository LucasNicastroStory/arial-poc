"""Name normalization for BR-103(a), (e), (f)."""

from __future__ import annotations

import pytest

from arial.domain.intake.names import normalize_name, parse_guarantors, same_name


@pytest.mark.parametrize(
    ("a", "b"),
    [
        ("Copperline Fabrication, Inc.", "COPPERLINE FABRICATION"),
        ("Saguaro Ridge Logistics LLC", "Saguaro Ridge Logistics"),
        ("Verde Canyon Foods Co.", "Verde Canyon Foods Corp"),
        ("Superstition Brewing Company", "Superstition Brewing Co"),
    ],
)
def test_same_entity(a: str, b: str) -> None:
    assert same_name(a, b)


def test_food_is_not_foods() -> None:
    assert not same_name("Verde Canyon Food Company", "Verde Canyon Foods Co.")


def test_normalize() -> None:
    assert normalize_name("Red Rock Dental Group, P.C.") == "red rock dental group p c"


def test_parse_guarantors() -> None:
    assert parse_guarantors("None") == []
    assert parse_guarantors("") == []
    assert parse_guarantors("Okafor Family Holdings LLC") == ["Okafor Family Holdings LLC"]
    assert parse_guarantors("A Person; B Holdings LLC") == ["A Person", "B Holdings LLC"]
