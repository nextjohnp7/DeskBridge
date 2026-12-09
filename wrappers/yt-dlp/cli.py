"""CLI entry point for the yt-dlp wrapper."""

from __future__ import annotations

import argparse
import sys

from .actions import download, extract_audio


def main(argv=None):
    parser = argparse.ArgumentParser(prog="deskbridge yt-dlp")
    sub = parser.add_subparsers(dest="command")

    dl = sub.add_parser("download", help="Download video or audio from a URL")
    dl.add_argument("--url", required=True, help="URL of the video or audio to download")
    dl.add_argument("--output", required=True, help="Output file path template")
    dl.add_argument("--format", default="best", help="Format selector (default: best)")
    dl.add_argument("--confirm", action="store_true", help="Skip confirmation prompt")

    ea = sub.add_parser("extract_audio", help="Download and extract audio only from a video URL")
    ea.add_argument("--url", required=True, help="URL of the video to extract audio from")
    ea.add_argument("--output", required=True, help="Output audio file path template")
    ea.add_argument("--format", default="mp3", choices=["mp3", "m4a", "opus", "flac", "wav", "aac"], help="Audio format (default: mp3)")
    ea.add_argument("--confirm", action="store_true", help="Skip confirmation prompt")

    args = parser.parse_args(argv)

    if args.command == "download":
        result = download(args.url, args.output, args.format)
    elif args.command == "extract_audio":
        result = extract_audio(args.url, args.output, args.format)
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
