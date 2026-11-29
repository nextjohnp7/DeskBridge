"""CLI entry point for the Graphviz wrapper."""

from __future__ import annotations

import argparse
import sys

from .actions import render


def main(argv=None):
    parser = argparse.ArgumentParser(prog="deskbridge graphviz")
    sub = parser.add_subparsers(dest="command")

    rend = sub.add_parser("render", help="Render a DOT graph description to an image file")
    rend.add_argument("--input", required=True, help="Input DOT file path")
    rend.add_argument("--output", required=True, help="Output image file path")
    rend.add_argument("--format", default="svg", choices=["svg", "png", "pdf", "jpg", "gif", "ps", "eps"], help="Output format (default: svg)")
    rend.add_argument("--confirm", action="store_true", help="Skip confirmation prompt")

    args = parser.parse_args(argv)

    if args.command == "render":
        result = render(args.input, args.output, args.format)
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
