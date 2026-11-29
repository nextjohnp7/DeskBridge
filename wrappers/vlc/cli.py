"""CLI entry point for the VLC wrapper."""

from __future__ import annotations

import argparse
import sys

from .actions import play, snapshot


def main(argv=None):
    parser = argparse.ArgumentParser(prog="deskbridge vlc")
    sub = parser.add_subparsers(dest="command")

    snap = sub.add_parser("snapshot", help="Take a snapshot from a video file at a specific timestamp")
    snap.add_argument("--input", required=True, help="Input video file path")
    snap.add_argument("--output", required=True, help="Output snapshot image file path")
    snap.add_argument("--timestamp", default="30", help="Timestamp in seconds (default: 30)")
    snap.add_argument("--confirm", action="store_true", help="Skip confirmation prompt")

    pl = sub.add_parser("play", help="Play a media file via VLC CLI")
    pl.add_argument("--input", required=True, help="Input media file path")
    pl.add_argument("--confirm", action="store_true", help="Skip confirmation prompt")

    args = parser.parse_args(argv)

    if args.command == "snapshot":
        result = snapshot(args.input, args.output, args.timestamp)
    elif args.command == "play":
        result = play(args.input)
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
