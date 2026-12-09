"""CLI entry point for the FFmpeg wrapper."""

from __future__ import annotations

import argparse
import sys

from .actions import compress, convert, extract_audio


def main(argv=None):
    parser = argparse.ArgumentParser(prog="deskbridge ffmpeg")
    sub = parser.add_subparsers(dest="command")

    conv = sub.add_parser("convert", help="Convert a media file to a different format")
    conv.add_argument("--input", required=True, help="Input media file path")
    conv.add_argument("--output", required=True, help="Output media file path")
    conv.add_argument("--preset", default="medium", help="FFmpeg preset (default: medium)")
    conv.add_argument("--confirm", action="store_true", help="Skip confirmation prompt")

    comp = sub.add_parser("compress", help="Compress a video file by reducing bitrate")
    comp.add_argument("--input", required=True, help="Input video file path")
    comp.add_argument("--output", required=True, help="Output video file path")
    comp.add_argument("--bitrate", default="1M", help="Target bitrate (default: 1M)")
    comp.add_argument("--confirm", action="store_true", help="Skip confirmation prompt")

    ext = sub.add_parser("extract_audio", help="Extract audio track from a video file")
    ext.add_argument("--input", required=True, help="Input video file path")
    ext.add_argument("--output", required=True, help="Output audio file path")
    ext.add_argument("--confirm", action="store_true", help="Skip confirmation prompt")

    args = parser.parse_args(argv)

    if args.command == "convert":
        result = convert(args.input, args.output, args.preset)
    elif args.command == "compress":
        result = compress(args.input, args.output, args.bitrate)
    elif args.command == "extract_audio":
        result = extract_audio(args.input, args.output)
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
