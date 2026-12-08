"""CLI entry point for the Git wrapper."""

from __future__ import annotations

import argparse
import sys

from .actions import commit, pull, push, status


def main(argv=None):
    parser = argparse.ArgumentParser(prog="deskbridge git")
    sub = parser.add_subparsers(dest="command")

    st = sub.add_parser("status", help="Show the working tree status")
    st.add_argument("--path", default=".", help="Repository path (default: current directory)")
    st.add_argument("--confirm", action="store_true", help="Skip confirmation prompt")

    cm = sub.add_parser("commit", help="Commit staged changes with a message")
    cm.add_argument("--message", required=True, help="Commit message")
    cm.add_argument("--path", default=".", help="Repository path (default: current directory)")
    cm.add_argument("--confirm", action="store_true", help="Skip confirmation prompt")

    pl = sub.add_parser("pull", help="Fetch and integrate changes from remote")
    pl.add_argument("--path", default=".", help="Repository path (default: current directory)")
    pl.add_argument("--confirm", action="store_true", help="Skip confirmation prompt")

    ps = sub.add_parser("push", help="Push commits to remote repository")
    ps.add_argument("--path", default=".", help="Repository path (default: current directory)")
    ps.add_argument("--remote", default="origin", help="Remote name (default: origin)")
    ps.add_argument("--branch", default="main", help="Branch name (default: main)")
    ps.add_argument("--confirm", action="store_true", help="Skip confirmation prompt")

    args = parser.parse_args(argv)

    if args.command == "status":
        result = status(args.path)
    elif args.command == "commit":
        result = commit(args.message, args.path)
    elif args.command == "pull":
        result = pull(args.path)
    elif args.command == "push":
        result = push(args.path, args.remote, args.branch)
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
