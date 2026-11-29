"""CLI entry point for the MuseScore wrapper."""

from __future__ import annotations

import argparse
import sys

from .actions import convert


def main(argv=None):
    parser = argparse.ArgumentParser(prog="deskbridge musescore")
    sub = parser.add_subparsers(dest="command")

    conv = sub.add_parser("convert", help="Convert a MuseScore file to another format")
    conv.add_argument("--input", required=True, help="Input MuseScore file path (.mscz)")
    conv.add_argument("--output", required=True, help="Output file path")
    conv.add_argument("--format", default="pdf", choices=["pdf", "midi", "mp3"], help="Output format (default: pdf)")
    conv.add_argument("--confirm", action="store_true", help="Skip confirmation prompt")

    args = parser.parse_args(argv)

    if args.command == "convert":
        result = convert(args.input, args.output, args.format)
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
