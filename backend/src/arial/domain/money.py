"""Exact money and percent handling (Constitution II). The one place rounding happens."""

from __future__ import annotations

import re
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

CENT = Decimal("0.01")
_MONEY_RE = re.compile(r"^\s*\$?\s*(-?[\d,]+(?:\.\d+)?)\s*$")
_PCT_RE = re.compile(r"^\s*(-?\d+(?:\.\d+)?)\s*%?\s*$")


def round_half_up(value: Decimal, places: int = 2) -> Decimal:
    """Round half away from zero to `places` decimals."""
    return value.quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)


def parse_money(text: str) -> Decimal:
    """'1250000.00', '1,250,000.00' or '$1,250,000.00' -> Decimal('1250000.00')."""
    match = _MONEY_RE.match(text)
    if not match:
        raise ValueError(f"not an amount: {text!r}")
    raw = match.group(1).replace(",", "")
    try:
        return round_half_up(Decimal(raw))
    except InvalidOperation as exc:  # pragma: no cover - regex already guards
        raise ValueError(f"not an amount: {text!r}") from exc


def parse_pct(text: str) -> Decimal:
    """'6.50' or '6.50%' -> Decimal('6.50') (percent points, not a fraction)."""
    match = _PCT_RE.match(text)
    if not match:
        raise ValueError(f"not a percentage: {text!r}")
    return Decimal(match.group(1))


def money_str(value: Decimal) -> str:
    """Decimal string with two places, as used in JSON: '1250000.00'."""
    return f"{round_half_up(value):f}"


def money_display(value: Decimal) -> str:
    """Grouped for messages: '1,250,000.00'."""
    return f"{round_half_up(value):,.2f}"
