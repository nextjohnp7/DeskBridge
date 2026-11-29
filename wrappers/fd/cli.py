"""CLI entry point for the fd wrapper."""

from __future__ import annotations

import argparse
import sys

from .actions import find


def main(argv=None):
    parser = argparse.ArgumentParser(prog="deskbridge fd")
    sub = parser.add_subparsers(dest="command")

    find_p = sub.add_parser("find", help="Find files or directories matching a name pattern")
    find_p.add_argument("--pattern", required=True, help="File name pattern (regex)")
    find_p.add_argument("--path", required=True, help="Directory path to search")
    find_p.add_argument("--type", default="f", choices=["f", "d", "l"], help="Entry type (default: f)")
    find_p.add_argument("--confirm", action="store_true", help="Skip confirmation prompt")

    args = parser.parse_args(argv)

    if args.command == "find":
        result = find(args.pattern, args.path, args.type)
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
