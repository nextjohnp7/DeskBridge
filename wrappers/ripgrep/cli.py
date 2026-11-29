"""CLI entry point for the ripgrep wrapper."""

from __future__ import annotations

import argparse
import sys

from .actions import search


def main(argv=None):
    parser = argparse.ArgumentParser(prog="deskbridge ripgrep")
    sub = parser.add_subparsers(dest="command")

    srch = sub.add_parser("search", help="Search for a pattern in files or directories")
    srch.add_argument("--pattern", required=True, help="Search pattern (regex or literal text)")
    srch.add_argument("--path", required=True, help="Directory or file path to search")
    srch.add_argument("--case-sensitive", action="store_true", help="Enable case-sensitive search")
    srch.add_argument("--confirm", action="store_true", help="Skip confirmation prompt")

    args = parser.parse_args(argv)

    if args.command == "search":
        result = search(args.pattern, args.path, args.case_sensitive)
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
