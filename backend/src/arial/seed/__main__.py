"""`python -m arial.seed`: load the seed data into the configured database (FR-006)."""

from __future__ import annotations

import sys

from arial.adapters.db.session import get_engine
from arial.seed.loader import default_seed_dir, load_users


def main() -> int:
    seed_dir = default_seed_dir()
    count = load_users(get_engine(), seed_dir)
    print(f"[arial] seed users loaded: {count} (from {seed_dir})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
