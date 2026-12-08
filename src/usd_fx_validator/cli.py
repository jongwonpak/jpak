"""Command-line interface: ``usd-fx-validate stage.usd --conventions conventions.yaml``."""

from __future__ import annotations

import argparse
import sys

from .conventions import load_conventions
from .report import format_json, format_text
from .validator import Validator


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="usd-fx-validate",
        description="Validate a published FX USD layer against studio conventions.",
    )
    p.add_argument("stage", help="USD file to validate (.usd, .usda, .usdc)")
    p.add_argument(
        "--conventions",
        "-c",
        required=True,
        help="YAML file describing the studio conventions",
    )
    p.add_argument(
        "--format",
        "-f",
        choices=["text", "json"],
        default="text",
        help="report format (default: text)",
    )
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        rules = load_conventions(args.conventions)
    except (OSError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2

    try:
        report = Validator(rules).validate(args.stage)
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2

    if args.format == "json":
        print(format_json(report))
    else:
        print(format_text(report))
    return 0 if report.passed else 1


if __name__ == "__main__":
    sys.exit(main())
