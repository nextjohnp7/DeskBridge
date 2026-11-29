"""CLI entry point for the yq wrapper."""

from __future__ import annotations

import argparse
import sys

from .actions import eval_yaml


def main(argv=None):
    parser = argparse.ArgumentParser(prog="deskbridge yq")
    sub = parser.add_subparsers(dest="command")

    ev = sub.add_parser("eval", help="Evaluate a yq expression against a YAML file")
    ev.add_argument("--input", required=True, help="Input YAML file path")
    ev.add_argument("--expression", required=True, help="yq expression (e.g. .server.port)")
    ev.add_argument("--confirm", action="store_true", help="Skip confirmation prompt")

    args = parser.parse_args(argv)

    if args.command == "eval":
        result = eval_yaml(args.input, args.expression)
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
