"""CLI entry point for the ImageMagick wrapper."""

from __future__ import annotations

import argparse
import sys

from .actions import convert, crop, resize


def main(argv=None):
    parser = argparse.ArgumentParser(prog="deskbridge imagemagick")
    sub = parser.add_subparsers(dest="command")

    conv = sub.add_parser("convert", help="Convert an image to a different format")
    conv.add_argument("--input", required=True, help="Input image file path")
    conv.add_argument("--output", required=True, help="Output image file path")
    conv.add_argument("--confirm", action="store_true", help="Skip confirmation prompt")

    res = sub.add_parser("resize", help="Resize an image to specified dimensions")
    res.add_argument("--input", required=True, help="Input image file path")
    res.add_argument("--output", required=True, help="Output image file path")
    res.add_argument("--geometry", default="800x600", help="Resize geometry (default: 800x600)")
    res.add_argument("--confirm", action="store_true", help="Skip confirmation prompt")

    crp = sub.add_parser("crop", help="Crop an image to specified dimensions")
    crp.add_argument("--input", required=True, help="Input image file path")
    crp.add_argument("--output", required=True, help="Output image file path")
    crp.add_argument("--geometry", default="400x300+10+10", help="Crop geometry (default: 400x300+10+10)")
    crp.add_argument("--confirm", action="store_true", help="Skip confirmation prompt")

    args = parser.parse_args(argv)

    if args.command == "convert":
        result = convert(args.input, args.output)
    elif args.command == "resize":
        result = resize(args.input, args.output, args.geometry)
    elif args.command == "crop":
        result = crop(args.input, args.output, args.geometry)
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
