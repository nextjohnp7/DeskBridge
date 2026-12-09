"""CLI entry point for the LibreOffice wrapper."""

from __future__ import annotations

import argparse
import sys

from .actions import convert_to_pdf


def main(argv=None):
    parser = argparse.ArgumentParser(prog="deskbridge libreoffice")
    sub = parser.add_subparsers(dest="command")

    conv = sub.add_parser("convert_to_pdf", help="Convert an office document to PDF")
    conv.add_argument("--input", required=True, help="Input office document file path")
    conv.add_argument("--output_dir", required=True, help="Output directory for the PDF file")
    conv.add_argument("--confirm", action="store_true", help="Skip confirmation prompt")

    args = parser.parse_args(argv)

    if args.command == "convert_to_pdf":
        result = convert_to_pdf(args.input, args.output_dir)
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
