"""tools/check_synthetic.py accepts synthetic identifiers and rejects real-looking ones (FR-017)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from typing import Any

import pytest

TOOL = Path(__file__).resolve().parents[3] / "tools" / "check_synthetic.py"


@pytest.fixture(scope="module")
def checker() -> Any:
    spec = importlib.util.spec_from_file_location("check_synthetic", TOOL)
    assert spec and spec.loader
    module: Any = importlib.util.module_from_spec(spec)
    sys.modules["check_synthetic"] = module
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize(
    "text",
    [
        '"tax_id": "00-2468135"',
        "Federal tax ID: 00-1234567",
        "Email: hannah.okafor@verdecanyon.example",
        "notices@demobank.example and ops@sub.demobank.example",
        "Loan No. 4100-0117",  # loan number, not a tax ID
        "UCC financing statement filed as AZ 2022-0008821",  # filing number
        "Phone: (480) 555-0161",
        "Dated 2026-12-15",
    ],
)
def test_accepts_synthetic_or_unrelated_values(checker: Any, text: str) -> None:
    assert checker.scan_text(text) == []


@pytest.mark.parametrize(
    ("text", "kind"),
    [
        ('"tax_id": "12-3456789"', "tax ID"),
        ("EIN 98-7654321 on file", "tax ID"),
        ("Email: someone@gmail.com", "email"),
        ("cfo@realbank.com.example.org", "email"),
    ],
)
def test_rejects_real_looking_values(checker: Any, text: str, kind: str) -> None:
    findings = checker.scan_text(text, "x.json")
    assert len(findings) == 1
    assert kind in findings[0].kind
    assert str(findings[0]).startswith("x.json:1:")


def test_cli_exit_codes(checker: Any, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    good = tmp_path / "good.json"
    good.write_text('{"tax_id": "00-1111111", "email": "a@b.example"}', encoding="utf-8")
    assert checker.main([str(tmp_path)]) == 0
    (tmp_path / "bad.csv").write_text("name,tax_id\nX,45-1111111\n", encoding="utf-8")
    assert checker.main([str(tmp_path)]) == 1
    assert "bad.csv:2: tax ID" in capsys.readouterr().out
