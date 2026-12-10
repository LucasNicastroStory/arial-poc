"""`python -m arial.seed`: load users, then the seeded portfolio loans (FR-006, 04 section 5)."""

from __future__ import annotations

import sys

from arial.adapters.db.session import get_engine
from arial.bootstrap import build_container
from arial.config import get_settings
from arial.seed.loader import load_users
from arial.seed.portfolio import seed_portfolio


def main() -> int:
    engine = get_engine()
    container = build_container(get_settings(), recorded=True)  # seed data is always recorded
    count = load_users(engine, container.seed_dir)
    print(f"[arial] seed users loaded: {count} (from {container.seed_dir})")
    result = seed_portfolio(engine, container)
    done, present = len(result.activated), len(result.skipped)
    print(f"[arial] seed loans: {done} activated, {present} already present")
    print(f"[arial] seed default cases: {len(result.cases)} added")
    print(f"[arial] seed communications: {result.communications} added")
    print(f"[arial] alerts evaluated for {result.alerts} loans")
    for key, reason in result.failed:
        print(f"[arial] seed loan {key} not loaded: {reason}", file=sys.stderr)
    return 1 if result.failed else 0


if __name__ == "__main__":
    sys.exit(main())
