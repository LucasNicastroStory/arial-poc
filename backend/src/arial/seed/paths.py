"""Where the seed files live."""

from __future__ import annotations

import os
from pathlib import Path


def default_seed_dir() -> Path:
    """`ARIAL_SEED_DIR` in the container, otherwise `seed/` at the repository root."""
    configured = os.environ.get("ARIAL_SEED_DIR")
    if configured:
        return Path(configured)
    return Path(__file__).resolve().parents[4] / "seed"
