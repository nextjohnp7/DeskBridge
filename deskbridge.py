"""DeskBridge CLI entry point.

Thin CLI layer: parses arguments and dispatches to core.service.
No business logic lives here — all security checks, execution, and
logging are handled by the service layer.
"""

from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.service import (
    activity_read_logs,
    chart_generate,
    desktop_capture,
    desktop_click,
    desktop_drag,
    desktop_focus_app,
    desktop_key,
    desktop_list_apps,
    desktop_list_backends,
    desktop_list_windows,
    desktop_scroll,
    desktop_type,
    execute_wrapper_action,
    install_wrapper_app,
    list_wrappers,
)


def _build_desktop_parser() -> argparse.ArgumentParser:
    """Build the `deskbridge desktop` subcommand parser."""
    parser = argparse.ArgumentParser(prog="deskbridge desktop")
    sub = parser.add_subparsers(dest="desktop_action")

    # capture
    cap = sub.add_parser("capture", help="Capture screenshot")
    cap.add_argument("--app", help="Target application name")
    cap.add_argument("--mode", default="som", choices=["som", "vision", "ax"])

    # click
    clk = sub.add_parser("click", help="Click an element")
    clk.add_argument("--element", type=int, help="SOM element index (1-based)")
    clk.add_argument("--coordinate", nargs=2, type=int, metavar=("X", "Y"))
    clk.add_argument("--app", help="Target application name")
    clk.add_argument("--button", default="left", choices=["left", "right", "middle"])
    clk.add_argument("--delivery-mode", default="background", choices=["background", "foreground"])
    clk.add_argument("--confirm", action="store_true", help="Skip confirmation prompt")

    # type
    typ = sub.add_parser("type", help="Type text")
    typ.add_argument("text", help="Text to type")
    typ.add_argument("--app", help="Target application name")
    typ.add_argument("--delivery-mode", default="background", choices=["background", "foreground"])
    typ.add_argument("--confirm", action="store_true", help="Skip confirmation prompt")

    # key
    key = sub.add_parser("key", help="Press key combination")
    key.add_argument("keys", help="Key combo, e.g. ctrl+s, return, escape")
    key.add_argument("--app", help="Target application name")
    key.add_argument("--delivery-mode", default="background", choices=["background", "foreground"])
    key.add_argument("--confirm", action="store_true", help="Skip confirmation prompt")

    # scroll
    scr = sub.add_parser("scroll", help="Scroll")
    scr.add_argument("direction", choices=["up", "down", "left", "right"])
    scr.add_argument("--amount", type=int, default=3, help="Scroll ticks (default 3)")
    scr.add_argument("--app", help="Target application name")
    scr.add_argument("--delivery-mode", default="background", choices=["background", "foreground"])

    # drag
    drg = sub.add_parser("drag", help="Drag from one point to another")
    drg.add_argument("--from-element", type=int, help="Source SOM element index")
    drg.add_argument("--from-coordinate", nargs=2, type=int, metavar=("X", "Y"))
    drg.add_argument("--to-element", type=int, help="Target SOM element index")
    drg.add_argument("--to-coordinate", nargs=2, type=int, metavar=("X", "Y"))
    drg.add_argument("--app", help="Target application name")
    drg.add_argument("--delivery-mode", default="background", choices=["background", "foreground"])
    drg.add_argument("--confirm", action="store_true", help="Skip confirmation prompt")

    sub.add_parser("list-apps", help="List running applications")
    sub.add_parser("list-windows", help="List open windows")

    foc = sub.add_parser("focus-app", help="Focus an application")
    foc.add_argument("app", help="Application name")
    foc.add_argument("--raise-window", action="store_true", help="Bring window to front")

    return parser


def _handle_desktop(argv: list) -> int:
    """Handle `deskbridge desktop <action> [options]`. Returns exit code."""
    parser = _build_desktop_parser()
    args = parser.parse_args(argv)

    if not args.desktop_action:
        parser.print_help()
        return 1

    if args.desktop_action == "capture":
        result = desktop_capture(app=args.app, mode=args.mode)
        print(result.get("message", result.get("error", "Unknown result")))
        if result.get("screenshot_path"):
            print(f"Screenshot saved: {result['screenshot_path']}")
        return 0 if result["ok"] else 1

    if args.desktop_action == "click":
        result = desktop_click(
            element=args.element,
            coordinate=args.coordinate,
            app=args.app,
            button=args.button,
            confirm=args.confirm,
        )
        print(result.get("message", result.get("error", "Unknown result")))
        if result.get("screenshot_path"):
            print(f"Screenshot: {result['screenshot_path']}")
        return 0 if result["ok"] else 1

    if args.desktop_action == "type":
        result = desktop_type(text=args.text, app=args.app, confirm=args.confirm)
        print(result.get("message", result.get("error", "Unknown result")))
        return 0 if result["ok"] else 1

    if args.desktop_action == "key":
        result = desktop_key(keys=args.keys, app=args.app, confirm=args.confirm)
        print(result.get("message", result.get("error", "Unknown result")))
        return 0 if result["ok"] else 1

    if args.desktop_action == "scroll":
        result = desktop_scroll(
            direction=args.direction,
            amount=args.amount,
            app=args.app,
        )
        print(result.get("message", result.get("error", "Unknown result")))
        return 0 if result["ok"] else 1

    if args.desktop_action == "drag":
        result = desktop_drag(
            from_element=args.from_element,
            from_coordinate=args.from_coordinate,
            to_element=args.to_element,
            to_coordinate=args.to_coordinate,
            app=args.app,
            confirm=args.confirm,
        )
        print(result.get("message", result.get("error", "Unknown result")))
        return 0 if result["ok"] else 1

    if args.desktop_action == "list-apps":
        result = desktop_list_apps()
        print(result.get("message", result.get("error", "Unknown result")))
        for a in result.get("apps", []):
            print(f"  - {a}")
        return 0 if result["ok"] else 1

    if args.desktop_action == "list-windows":
        result = desktop_list_windows()
        print(result.get("message", result.get("error", "Unknown result")))
        for w in result.get("windows", []):
            print(f"  - {w}")
        return 0 if result["ok"] else 1

    if args.desktop_action == "focus-app":
        result = desktop_focus_app(app=args.app, raise_window=args.raise_window)
        print(result.get("message", result.get("error", "Unknown result")))
        return 0 if result["ok"] else 1

    parser.print_help()
    return 1


def _handle_wrapper(app_name: str, command: list) -> int:
    """Handle wrapper execution. Returns exit code."""
    if not command:
        print("[FAILED] No action specified")
        return 1

    action_name = command[0]
    action_args = {}
    remaining = command[1:] if len(command) > 1 else []
    i = 0
    while i < len(remaining):
        if remaining[i].startswith("--"):
            key = remaining[i][2:]
            if i + 1 < len(remaining) and not remaining[i + 1].startswith("--"):
                action_args[key] = remaining[i + 1]
                i += 2
            else:
                action_args[key] = True
                i += 1
        else:
            i += 1

    result = execute_wrapper_action(app_name, action_name, action_args)
    if result["ok"]:
        print(f"[OK] {result['message']}")
        return 0
    print(f"[FAILED] {result.get('error', 'Unknown error')}")
    return 1


def main(argv=None):
    parser = argparse.ArgumentParser(prog="deskbridge")
    parser.add_argument(
        "app",
        help="Application wrapper name, 'install', 'log', 'chart', 'desktop', or 'wrappers'",
    )
    parser.add_argument(
        "command",
        nargs=argparse.REMAINDER,
        help="Command and arguments for the wrapper or subcommand",
    )
    args = parser.parse_args(argv)

    if args.app == "install":
        if not args.command:
            print("[FAILED] install requires an app name: deskbridge install <app_name>")
            return 1
        result = install_wrapper_app(args.command[0])
        if result["ok"]:
            print(f"[OK] {result['message']}")
            print("Edit manifest.json, actions.py, and cli.py to define real actions.")
            return 0
        print(f"[FAILED] {result['error']}")
        return 1

    if args.app == "log":
        limit = None
        if args.command and args.command[0].isdigit():
            limit = int(args.command[0])
        result = activity_read_logs(limit)
        if not result["logs"]:
            print("No activity logs found.")
            return 0
        for entry in result["logs"]:
            status_icon = "[OK]" if entry["status"] == "success" else "[FAILED]"
            print(f"{status_icon} {entry['timestamp']} {entry['app']} {entry['action']} {entry['message']}")
        return 0

    if args.app == "chart":
        result = chart_generate()
        print(f"[OK] {result['message']}")
        return 0

    if args.app == "desktop":
        return _handle_desktop(args.command)

    if args.app == "wrappers":
        result = list_wrappers()
        for w in result["wrappers"]:
            print(f"  - {w.get('name', 'unknown')} v{w.get('version', '?')} ({w.get('target_app', '?')})")
        return 0

    # Wrapper execution
    return _handle_wrapper(args.app, args.command)


if __name__ == "__main__":
    sys.exit(main() or 0)
