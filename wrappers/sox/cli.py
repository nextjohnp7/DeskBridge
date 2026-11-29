"""CLI entry point for the SoX wrapper."""

from __future__ import annotations

import argparse
import sys

from .actions import merge, resample


def main(argv=None):
    parser = argparse.ArgumentParser(prog="deskbridge sox")
    sub = parser.add_subparsers(dest="command")

    mg = sub.add_parser("merge", help="Merge multiple audio tracks into one file")
    mg.add_argument("--inputs", required=True, help="Comma-separated list of input audio file paths")
    mg.add_argument("--output", required=True, help="Output audio file path")
    mg.add_argument("--confirm", action="store_true", help="Skip confirmation prompt")

    rs = sub.add_parser("resample", help="Change the sample rate of an audio file")
    rs.add_argument("--input", required=True, help="Input audio file path")
    rs.add_argument("--output", required=True, help="Output audio file path")
    rs.add_argument("--rate", default="44100", choices=["8000", "11025", "16000", "22050", "32000", "44100", "48000", "96000", "192000"], help="Target sample rate (default: 44100)")
    rs.add_argument("--confirm", action="store_true", help="Skip confirmation prompt")

    args = parser.parse_args(argv)

    if args.command == "merge":
        result = merge(args.inputs, args.output)
    elif args.command == "resample":
        result = resample(args.input, args.output, args.rate)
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
