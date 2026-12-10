"""SeedIntakeQueue: packages from seed/loans/*.json with their committed PDFs (FR-113, FR-114)."""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
from typing import Any

from arial.application.ports import PackageFile, QueuePackage


class SeedIntakeQueue:
    def __init__(self, seed_dir: Path) -> None:
        self._seed = seed_dir
        self._packages = {p.key: p for p in self._load()}

    def packages(self) -> list[QueuePackage]:
        waiting = [p for p in self._packages.values() if p.in_queue]
        # Newest first; ties in key order so the list is stable (04 section 6.6).
        return sorted(waiting, key=lambda p: (-(p.received or dt.date.min).toordinal(), p.key))

    def package(self, key: str) -> QueuePackage | None:
        return self._packages.get(key)

    def read(self, key: str, filename: str) -> bytes:
        if "/" in filename or "\\" in filename or filename.startswith("."):
            raise ValueError("invalid file name")
        return (self._seed / "pdf" / key / filename).read_bytes()

    def _load(self) -> list[QueuePackage]:
        packages = []
        for path in sorted((self._seed / "loans").glob("*.json")):
            loan: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
            key = loan["key"]
            names = self._filenames(key)
            held = set(loan.get("heldBackDocuments", []))
            queue = loan.get("queue") or {}
            files = tuple(
                PackageFile(names[t], t) for t in loan["documents"] if t not in held and t in names
            )
            late = tuple(PackageFile(names[t], t) for t in loan["documents"] if t in held)
            packages.append(
                QueuePackage(
                    key=key,
                    borrower=loan["borrower"],
                    loan_number=loan["loanNumber"],
                    principal=loan["documents"]["PROMISSORY_NOTE"]["principal"],
                    received=dt.date.fromisoformat(queue["received"]) if queue else None,
                    source=queue.get("from"),
                    note=queue.get("note") or None,
                    files=files,
                    held_back=late,
                    in_queue=bool(queue),
                )
            )
        return packages

    def _filenames(self, key: str) -> dict[str, str]:
        names = {}
        for rec in sorted((self._seed / "llm-recordings" / key).glob("*.json")):
            data = json.loads(rec.read_text(encoding="utf-8"))
            names[rec.stem] = data["file"]["filename"]
        return names
