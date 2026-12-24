"""Command line interface for semantic catalog authoring."""

from __future__ import annotations

import argparse
import sys

from pydantic import ValidationError

from app.semantic.catalog import validate_catalog_file


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate a governed analytics semantic catalog.")
    subparsers = parser.add_subparsers(dest="command", required=True)
    validate = subparsers.add_parser("validate", help="validate a JSON semantic catalog")
    validate.add_argument("catalog", help="path to the catalog JSON file")
    args = parser.parse_args()

    try:
        print(validate_catalog_file(args.catalog))
    except (ValueError, ValidationError) as exc:
        print(f"Catalog validation failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
