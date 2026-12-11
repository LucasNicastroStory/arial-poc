"""Write the API's OpenAPI schema to docs/openapi.json, or check that it is current.

Run from backend/ so the app imports: `uv run python ../tools/export_openapi.py [--check]`.
With --check it writes nothing and exits 1 if the committed file differs from the app
(T065, research R9). The frontend types in src/api/schema.d.ts are generated from this file.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

TARGET = Path(__file__).resolve().parent.parent / "docs" / "openapi.json"


def render() -> str:
    from arial.api.main import app

    return json.dumps(app.openapi(), indent=2) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail if docs/openapi.json is stale")
    args = parser.parse_args(argv)

    fresh = render()
    if args.check:
        current = TARGET.read_text(encoding="utf-8") if TARGET.exists() else ""
        if current != fresh:
            print(
                "docs/openapi.json is out of date with the API. Run `make docs` and commit "
                "docs/openapi.json and frontend/src/api/schema.d.ts.",
                file=sys.stderr,
            )
            return 1
        print("docs/openapi.json is current")
        return 0

    TARGET.write_text(fresh, encoding="utf-8")
    print(f"Wrote {TARGET.relative_to(TARGET.parent.parent)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
