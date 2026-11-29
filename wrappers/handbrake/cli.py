"""CLI entry point for the HandBrake wrapper."""

from __future__ import annotations

import argparse
import sys

from .actions import transcode


def main(argv=None):
    parser = argparse.ArgumentParser(prog="deskbridge handbrake")
    sub = parser.add_subparsers(dest="command")

    tr = sub.add_parser("transcode", help="Transcode a video file using a HandBrake preset")
    tr.add_argument("--input", required=True, help="Input video file path")
    tr.add_argument("--output", required=True, help="Output video file path")
    tr.add_argument("--preset", default="Fast 1080p30", help="HandBrake preset (default: Fast 1080p30)")
    tr.add_argument("--confirm", action="store_true", help="Skip confirmation prompt")

    args = parser.parse_args(argv)

    if args.command == "transcode":
        result = transcode(args.input, args.output, args.preset)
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
