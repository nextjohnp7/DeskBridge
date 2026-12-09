"""CLI entry point for the Template wrapper.

Replace this file with real CLI logic for your target application.
"""

from __future__ import annotations

import argparse
import sys

from .actions import example_action


def main(argv=None):
    parser = argparse.ArgumentParser(prog="deskbridge template")
    sub = parser.add_subparsers(dest="command")

    example = sub.add_parser("example_action", help="Run example action")
    example.add_argument("--input", required=True, help="Input file path")
    example.add_argument("--output", required=True, help="Output file path")
    example.add_argument(
        "--confirm",
        action="store_true",
        help="Skip confirmation prompt (for automation)",
    )

    args = parser.parse_args(argv)

    if args.command == "example_action":
        result = example_action(args.input, args.output)
        if result["ok"]:
            print(f"[OK] {result['message']}")
        else:
            print(f"[FAILED] {result['error']}")
            sys.exit(1)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
