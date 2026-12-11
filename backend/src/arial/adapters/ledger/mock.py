"""MockLedgerAdapter: the POC servicing ledger, read from seed/ledger/<loan_number>.json."""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

from arial.application.ports import LedgerTxn


class MockLedgerAdapter:
    def __init__(self, ledger_dir: Path) -> None:
        self._dir = ledger_dir

    def get_transactions(self, loan_number: str) -> list[LedgerTxn] | None:
        path = self._dir / f"{loan_number}.json"
        if not path.is_file():
            return None
        rows = json.loads(path.read_text(encoding="utf-8"))
        return [
            LedgerTxn(
                transaction_id=r["id"],
                loan_number=r["loanNumber"],
                effective_date=dt.date.fromisoformat(r["effectiveDate"]),
                type=r["type"],
                amount=r["amount"],
                installment_number=int(r["installment"]),
            )
            for r in rows
        ]
