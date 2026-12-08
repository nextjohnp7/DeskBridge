"""CLI entry point for the Docker wrapper."""

from __future__ import annotations

import argparse
import sys

from .actions import images, ps, rm, stop


def main(argv=None):
    parser = argparse.ArgumentParser(prog="deskbridge docker")
    sub = parser.add_subparsers(dest="command")

    ps_p = sub.add_parser("ps", help="List running Docker containers")
    ps_p.add_argument("--confirm", action="store_true", help="Skip confirmation prompt")

    img = sub.add_parser("images", help="List Docker images")
    img.add_argument("--confirm", action="store_true", help="Skip confirmation prompt")

    st = sub.add_parser("stop", help="Stop a running Docker container")
    st.add_argument("container", help="Container name or ID to stop")
    st.add_argument("--confirm", action="store_true", help="Skip confirmation prompt")

    rm_p = sub.add_parser("rm", help="Remove a Docker container")
    rm_p.add_argument("container", help="Container name or ID to remove")
    rm_p.add_argument("--force", action="store_true", help="Force removal if running")
    rm_p.add_argument("--confirm", action="store_true", help="Skip confirmation prompt")

    args = parser.parse_args(argv)

    if args.command == "ps":
        result = ps()
    elif args.command == "images":
        result = images()
    elif args.command == "stop":
        result = stop(args.container)
    elif args.command == "rm":
        result = rm(args.container, args.force)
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
