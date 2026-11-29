"""CLI entry point for the ExifTool wrapper."""

from __future__ import annotations

import argparse
import sys

from .actions import read_metadata


def main(argv=None):
    parser = argparse.ArgumentParser(prog="deskbridge exiftool")
    sub = parser.add_subparsers(dest="command")

    rd = sub.add_parser("read", help="Read metadata tags from an image or video file")
    rd.add_argument("--input", required=True, help="Input media file path")
    rd.add_argument("--tag", help="Specific tag to read (optional)")
    rd.add_argument("--confirm", action="store_true", help="Skip confirmation prompt")

    args = parser.parse_args(argv)

    if args.command == "read":
        result = read_metadata(args.input, args.tag)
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
