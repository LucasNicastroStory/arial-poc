#!/usr/bin/env python3
"""Fail if seed data holds anything that looks like a real tax ID or a real email (FR-017).

    python tools/check_synthetic.py seed docs/spec-inputs/fixtures

Rules (Constitution VII):
* A tax ID (EIN shape NN-NNNNNNN) must start with the synthetic prefix 00-.
* An email address must use a domain ending in .example (RFC 2606 reserved).
Scans .json, .csv and .md files under the given folders. Standard library only.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path

TAX_ID = re.compile(r"(?<![\w-])(\d{2})-(\d{7})(?![\w-])")
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+)")
SUFFIXES = {".json", ".csv", ".md"}


@dataclass(frozen=True)
class Finding:
    path: str
    line: int
    kind: str
    value: str

    def __str__(self) -> str:
        return f"{self.path}:{self.line}: {self.kind}: {self.value}"


def scan_text(text: str, path: str = "<text>") -> list[Finding]:
    findings: list[Finding] = []
    for n, line in enumerate(text.splitlines(), start=1):
        for m in TAX_ID.finditer(line):
            if m.group(1) != "00":
                findings.append(Finding(path, n, "tax ID without the synthetic 00- prefix", m[0]))
        for m in EMAIL.finditer(line):
            if not m.group(1).lower().endswith(".example"):
                findings.append(Finding(path, n, "email outside the .example domain", m[0]))
    return findings


def files_under(roots: Iterable[Path]) -> Iterator[Path]:
    for root in roots:
        if root.is_file():
            yield root
        else:
            yield from sorted(p for p in root.rglob("*") if p.suffix in SUFFIXES and p.is_file())


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("paths", nargs="+", type=Path, help="files or folders to scan")
    args = parser.parse_args(argv)

    findings: list[Finding] = []
    count = 0
    for path in files_under(args.paths):
        count += 1
        findings.extend(scan_text(path.read_text(encoding="utf-8"), str(path)))
    for finding in findings:
        print(finding)
    print(f"synthetic-data check: {count} files, {len(findings)} problems")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
