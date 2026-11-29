"""CLI entry point for the Pandoc wrapper."""

from __future__ import annotations

import argparse
import sys

from .actions import convert


def main(argv=None):
    parser = argparse.ArgumentParser(prog="deskbridge pandoc")
    sub = parser.add_subparsers(dest="command")

    conv = sub.add_parser("convert", help="Convert a document from one format to another")
    conv.add_argument("--input", required=True, help="Input document file path")
    conv.add_argument("--output", required=True, help="Output document file path")
    conv.add_argument("--from", dest="from_format", default="markdown", help="Input format (default: markdown)")
    conv.add_argument("--to", dest="to_format", default="html", help="Output format (default: html)")
    conv.add_argument("--confirm", action="store_true", help="Skip confirmation prompt")

    args = parser.parse_args(argv)

    if args.command == "convert":
        result = convert(args.input, args.output, args.from_format, args.to_format)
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
