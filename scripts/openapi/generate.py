"""Writes docs/openapi.yaml from the FastAPI app. Run with --check in CI."""

import argparse
import sys
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.main import create_app  # noqa: E402

OUTPUT_PATH = ROOT / "docs" / "openapi.yaml"


def build_document() -> dict[str, Any]:
    """Returns the OpenAPI 3.1 document generated from the FastAPI routes."""
    document: dict[str, Any] = create_app().openapi()
    return document


def dump_yaml(document: dict[str, Any]) -> str:
    """Serializes the document in a stable, readable order."""
    return yaml.safe_dump(document, sort_keys=False, allow_unicode=True, width=100)


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate docs/openapi.yaml.")
    parser.add_argument(
        "--check",
        action="store_true",
        help="Fail if docs/openapi.yaml is missing or out of date.",
    )
    args = parser.parse_args()

    document = build_document()
    yaml_text = dump_yaml(document)

    if args.check:
        current = OUTPUT_PATH.read_text(encoding="utf-8") if OUTPUT_PATH.exists() else None
        if current != yaml_text:
            print("docs/openapi.yaml is stale.", file=sys.stderr)
            print(
                "Run `python scripts/openapi/generate.py` and commit the result.", file=sys.stderr
            )
            return 1
        print("docs/openapi.yaml is up to date.")
        return 0

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(yaml_text, encoding="utf-8")
    print(f"Wrote docs/openapi.yaml ({len(document.get('paths', {}))} paths)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
