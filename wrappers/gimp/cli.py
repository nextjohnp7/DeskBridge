"""CLI entry point for the GIMP wrapper."""

import argparse
import os
import sys

sys.path.insert(
    0,
    os.path.dirname(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ),
)

from core.confirm import confirm_action
from wrappers.gimp.actions import export_image


def main(argv=None):
    parser = argparse.ArgumentParser(prog="deskbridge gimp")
    sub = parser.add_subparsers(dest="command")

    export_p = sub.add_parser("export_image", help="Export an image with GIMP")
    export_p.add_argument("--input_path", required=True, help="Path to input image")
    export_p.add_argument("--output_path", required=True, help="Path to output image")
    export_p.add_argument(
        "--confirm",
        action="store_true",
        help="Accept confirmation without interactive prompt (for automation)",
    )

    args = parser.parse_args(argv)

    if args.command == "export_image":
        description = f"Export {args.input_path} to {args.output_path}"
        if args.confirm or confirm_action("medium", description):
            result = export_image(args.input_path, args.output_path)
            if result["ok"]:
                print(f"[OK] {result['message']}")
            else:
                print(f"[FAILED] {result['error']}")
                sys.exit(1)
        else:
            print("Cancelled by user.")
            sys.exit(0)
    else:
        parser.print_help()
        sys.exit(1)