"""CLI entry point for the Terraform wrapper."""

from __future__ import annotations

import argparse
import sys

from .actions import apply, destroy, init, plan


def main(argv=None):
    parser = argparse.ArgumentParser(prog="deskbridge terraform")
    sub = parser.add_subparsers(dest="command")

    init_p = sub.add_parser("init", help="Initialize a Terraform working directory")
    init_p.add_argument("--path", required=True, help="Terraform project directory path")
    init_p.add_argument("--confirm", action="store_true", help="Skip confirmation prompt")

    pl = sub.add_parser("plan", help="Generate and show an execution plan")
    pl.add_argument("--path", required=True, help="Terraform project directory path")
    pl.add_argument("--confirm", action="store_true", help="Skip confirmation prompt")

    ap = sub.add_parser("apply", help="Apply the execution plan")
    ap.add_argument("--path", required=True, help="Terraform project directory path")
    ap.add_argument("--auto-approve", action="store_true", help="Skip interactive approval")
    ap.add_argument("--confirm", action="store_true", help="Skip confirmation prompt")

    ds = sub.add_parser("destroy", help="Destroy all managed infrastructure")
    ds.add_argument("--path", required=True, help="Terraform project directory path")
    ds.add_argument("--auto-approve", action="store_true", help="Skip interactive approval")
    ds.add_argument("--confirm", action="store_true", help="Skip confirmation prompt")

    args = parser.parse_args(argv)

    if args.command == "init":
        result = init(args.path)
    elif args.command == "plan":
        result = plan(args.path)
    elif args.command == "apply":
        result = apply(args.path, args.auto_approve)
    elif args.command == "destroy":
        result = destroy(args.path, args.auto_approve)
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
