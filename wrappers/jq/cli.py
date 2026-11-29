"""CLI entry point for the jq wrapper."""

from __future__ import annotations

import argparse
import sys

from .actions import filter_json, validate_json


def main(argv=None):
    parser = argparse.ArgumentParser(prog="deskbridge jq")
    sub = parser.add_subparsers(dest="command")

    filt = sub.add_parser("filter", help="Filter JSON data using a jq expression")
    filt.add_argument("--input", required=True, help="Input JSON file path")
    filt.add_argument("--expression", required=True, help="jq filter expression")
    filt.add_argument("--output", help="Output file path (optional)")
    filt.add_argument("--confirm", action="store_true", help="Skip confirmation prompt")

    val = sub.add_parser("validate", help="Validate that a file contains valid JSON")
    val.add_argument("--input", required=True, help="Input JSON file path to validate")
    val.add_argument("--confirm", action="store_true", help="Skip confirmation prompt")

    args = parser.parse_args(argv)

    if args.command == "filter":
        result = filter_json(args.input, args.expression, args.output)
    elif args.command == "validate":
        result = validate_json(args.input)
    else:
        parser.print_help()
        sys.exit(1)

    if result["ok"]:
        print(f"[OK] {result['message']}")
    else:
        print(f"[FAILED] {result['error']}")
        sys.exit(1)


if __name__ == "__main__":
    main()
