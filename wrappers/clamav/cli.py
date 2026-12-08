"""CLI entry point for the ClamAV wrapper."""

from __future__ import annotations

import argparse
import sys

from .actions import scan


def main(argv=None):
    parser = argparse.ArgumentParser(prog="deskbridge clamav")
    sub = parser.add_subparsers(dest="command")

    sc = sub.add_parser("scan", help="Scan a file or directory for malware")
    sc.add_argument("--path", required=True, help="File or directory path to scan")
    sc.add_argument("--remove", action="store_true", help="Remove infected files (dangerous)")
    sc.add_argument("--confirm", action="store_true", help="Skip confirmation prompt")

    args = parser.parse_args(argv)

    if args.command == "scan":
        result = scan(args.path, args.remove)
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
