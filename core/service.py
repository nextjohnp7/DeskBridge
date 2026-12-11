"""DeskBridge service layer.

Central business logic shared by all transport layers (CLI, MCP, Hub).

This module is the single source of truth for:
- Wrapper execution (allowlist, confirmation, parameter validation)
- Desktop control (capture, click, type, key, scroll, drag, etc.)
- Activity logging (read, stats, clear)
- Chart generation
- Wrapper installation and listing

Transport layers (CLI, MCP server, Hub) must NOT contain business logic.
They only parse input, call service functions, and format output.
"""

from __future__ import annotations

import json
import os
import subprocess
from typing import Any

from core.activity_log import (
    clear_logs,
    get_log_stats,
    read_logs,
)
from core.chart_generator import generate_chart
from core.confirm import (
    DESKTOP_RISK_LEVELS,
    ConfirmationError,
    confirm_action,
    requires_confirmation,
    validate_action_permitted,
    validate_coordinates,
    validate_parameter,
)
from core.desktop_control import (
    active_backend,
    capture,
    click,
    drag,
    focus_app,
    list_apps,
    list_backends,
    list_windows,
    press_keys,
    scroll,
    type_text,
)
from core.installer import install_wrapper
from core.loader import load_wrapper
from core.security import (
    validate_coordinate_bounds,
    validate_path_safe,
    validate_timeout,
)


class ServiceError(Exception):
    """Raised when a service operation fails."""


# ============================================================================
# Wrapper service
# ============================================================================

def list_wrappers() -> dict:
    """List all installed wrappers with their manifests."""
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    wrappers_dir = os.path.join(base_dir, "wrappers")
    wrappers = []
    if not os.path.isdir(wrappers_dir):
        return {"ok": True, "wrappers": [], "count": 0}
    for name in sorted(os.listdir(wrappers_dir)):
        manifest_path = os.path.join(wrappers_dir, name, "manifest.json")
        if os.path.isfile(manifest_path):
            try:
                with open(manifest_path, "r", encoding="utf-8") as f:
                    manifest = json.load(f)
                wrappers.append(manifest)
            except (json.JSONDecodeError, OSError):
                continue
    return {"ok": True, "wrappers": wrappers, "count": len(wrappers)}


def install_wrapper_app(app_name: str) -> dict:
    """Install a new wrapper scaffold."""
    return install_wrapper(app_name)


def _build_cli_args(action_name: str, args: dict) -> list:
    """Build CLI argument list from action name and args dict."""
    cli_args = [action_name]
    for key, value in args.items():
        if isinstance(value, bool):
            if value:
                cli_args.append(f"--{key}")
        else:
            cli_args.append(f"--{key}")
            cli_args.append(str(value))
    return cli_args


def execute_wrapper_action(
    app_name: str,
    action_name: str,
    args: dict | None = None,
    confirm: bool = False,
) -> dict:
    """Execute a wrapper action with full security checks.

    Steps:
        1. Allowlist validation (app + action)
        2. Parameter validation (type, range)
        3. Confirmation (if medium/high risk and not --confirm)
        4. Execution via wrapper CLI module
        5. Activity logging

    Args:
        app_name: Wrapper name (e.g. "blender").
        action_name: Action name (e.g. "render").
        args: Action arguments.
        confirm: Skip interactive confirmation prompt.

    Returns:
        Dict with "ok", "message", or "error".
    """
    args = args or {}

    # Step 1: Allowlist validation
    try:
        validate_action_permitted(app_name, action_name, args)
    except ConfirmationError as exc:
        return {"ok": False, "error": str(exc)}

    # Step 2: Load manifest for arg type definitions (before parameter validation)
    try:
        manifest, _ = load_wrapper(app_name)
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": f"Unable to load wrapper '{app_name}': {exc}"}

    action_def = manifest.get("actions", {}).get(action_name, {})
    manifest_args = action_def.get("args", {})
    if not isinstance(manifest_args, dict):
        manifest_args = {}

    # Step 3: Parameter validation — validate each arg against manifest type
    validated_args: dict[str, Any] = {}
    for key, value in args.items():
        # Path traversal protection for file-like keys (always validated)
        if key in ("file", "path", "input", "output", "source", "destination"):
            try:
                validated_args[key] = validate_path_safe(str(value))
            except ValueError as exc:
                return {"ok": False, "error": str(exc)}
            continue

        # Range-validated keys (desktop control coordinates, etc.)
        if key in ("element", "from_element", "to_element"):
            try:
                validated_args[key] = validate_parameter(key, value, int, min_value=1)
            except ConfirmationError as exc:
                return {"ok": False, "error": str(exc)}
            continue
        if key == "amount":
            try:
                validated_args[key] = validate_parameter(key, value, int, min_value=1, max_value=100)
            except ConfirmationError as exc:
                return {"ok": False, "error": str(exc)}
            continue
        if key in ("x", "y"):
            try:
                validated_args[key] = validate_parameter(key, value, int, min_value=0, max_value=9999)
            except ConfirmationError as exc:
                return {"ok": False, "error": str(exc)}
            continue

        # Manifest-driven type validation
        arg_def = manifest_args.get(key, {})
        if isinstance(arg_def, dict):
            expected_type_str = arg_def.get("type", "string")
            if expected_type_str == "integer":
                try:
                    validated_args[key] = validate_parameter(key, value, int)
                except ConfirmationError as exc:
                    return {"ok": False, "error": str(exc)}
            elif expected_type_str in ("number", "float"):
                try:
                    validated_args[key] = validate_parameter(key, value, float)
                except ConfirmationError as exc:
                    return {"ok": False, "error": str(exc)}
            elif expected_type_str == "boolean":
                if not isinstance(value, bool):
                    return {
                        "ok": False,
                        "error": f"Parameter '{key}' must be a boolean, got {value!r}",
                    }
                validated_args[key] = value
            else:
                # string or unknown type — must be a string
                if not isinstance(value, str):
                    return {
                        "ok": False,
                        "error": f"Parameter '{key}' must be a string, got {value!r}",
                    }
                validated_args[key] = value
        else:
            # No manifest definition for this key — accept as-is
            validated_args[key] = value

    # Step 4: Confirmation
    risk_level = _get_action_risk_level(app_name, action_name)
    confirm_flag = validated_args.pop("confirm", False) or confirm
    if not confirm_flag and requires_confirmation(risk_level):
        try:
            approved = confirm_action(
                risk_level=risk_level,
                description=f"{action_name} on {app_name}",
                app=app_name,
                action=action_name,
                args=validated_args,
            )
        except ConfirmationError as exc:
            return {"ok": False, "error": str(exc)}
        if not approved:
            return {"ok": False, "error": "Cancelled by user"}

    # Step 4: Execution
    cli_args = _build_cli_args(action_name, validated_args)
    if confirm_flag:
        cli_args.append("--confirm")

    # Step 4: Execution — run wrapper CLI in an isolated subprocess with a
    # timeout so a crashing/hanging wrapper cannot take down DeskBridge.
    # Wrapper cli.py files define main() but lack a __main__ guard, so call
    # main() explicitly via a small runner that reads app/action/args from
    # sys.argv. This avoids building Python source code from strings,
    # eliminating code injection risk from app_name or cli_args.
    timeout = validate_timeout(None)
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    cmd = [
        "python", "-c",
        (
            "import sys, importlib; "
            "sys.path.insert(0, sys.argv[1]); "
            "m = importlib.import_module(sys.argv[2]); "
            "sys.argv = ['cli'] + sys.argv[3:]; "
            "m.main()"
        ),
        project_root,
        f"wrappers.{app_name}.cli",
        *cli_args,
    ]

    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            check=False,
        )
    except subprocess.TimeoutExpired:
        record_wrapper_action(
            app_name, action_name, validated_args, "failed",
            f"Wrapper exceeded time limit ({timeout}s)",
        )
        return {
            "ok": False,
            "error": f"Wrapper '{app_name}' action '{action_name}' "
            f"exceeded time limit ({timeout}s)",
        }
    except FileNotFoundError:
        record_wrapper_action(
            app_name, action_name, validated_args, "failed",
            "Wrapper CLI not found",
        )
        return {
            "ok": False,
            "error": f"Wrapper CLI not found for '{app_name}'",
        }

    stdout = proc.stdout or ""
    stderr = proc.stderr or ""
    detail = (stdout + "\n" + stderr).strip()

    if proc.returncode == 0:
        record_wrapper_action(
            app_name, action_name, validated_args, "success", detail
        )
        msg = detail.splitlines()[0] if detail else (
            f"Wrapper '{app_name}' action '{action_name}' completed"
        )
        return {"ok": True, "message": msg}

    record_wrapper_action(
        app_name, action_name, validated_args, "failed", detail
    )
    return {
        "ok": False,
        "error": detail or (
            f"Wrapper '{app_name}' action '{action_name}' "
            f"failed with exit code {proc.returncode}"
        ),
    }


def record_wrapper_action(
    app_name: str,
    action_name: str,
    args: dict,
    status: str,
    message: str = "",
) -> None:
    """Record a wrapper action to the activity log (internal helper)."""
    from core.activity_log import record_action

    record_action(
        app_name=app_name,
        action=action_name,
        args=args,
        status=status,
        message=message,
    )


def _get_action_risk_level(app_name: str, action_name: str) -> str:
    """Read risk level from wrapper manifest, defaulting to medium."""
    try:
        manifest, _ = load_wrapper(app_name)
        actions = manifest.get("actions", {})
        action_def = actions.get(action_name, {})
        return action_def.get("risk", "medium")
    except Exception:  # noqa: BLE001
        return "medium"


# ============================================================================
# Desktop service
# ============================================================================

def desktop_capture(app: str | None = None, mode: str = "som") -> dict:
    """Capture a screenshot."""
    try:
        return capture(app=app, mode=mode)
    except ConfirmationError as exc:
        return {"ok": False, "error": str(exc)}


def desktop_click(
    element: int | None = None,
    coordinate: list | None = None,
    app: str | None = None,
    button: str = "left",
    confirm: bool = False,
) -> dict:
    """Click an element or coordinate."""
    try:
        coordinate = validate_coordinates(coordinate) if coordinate else None
    except ConfirmationError as exc:
        return {"ok": False, "error": str(exc)}
    if coordinate:
        try:
            coordinate = list(validate_coordinate_bounds(coordinate[0], coordinate[1]))
        except ValueError as exc:
            return {"ok": False, "error": str(exc)}
    try:
        element = validate_parameter("element", element, int, min_value=1) if element else None
    except ConfirmationError as exc:
        return {"ok": False, "error": str(exc)}

    target = f"element #{element}" if element else f"coordinate {coordinate}"
    if not confirm:
        try:
            approved = confirm_action(
                risk_level=DESKTOP_RISK_LEVELS.get("click", "medium"),
                description=f"click on {target}",
                app=app or "desktop",
                action="click",
            )
        except ConfirmationError as exc:
            return {"ok": False, "error": str(exc)}
        if not approved:
            return {"ok": False, "error": "Cancelled by user"}

    try:
        return click(
            element=element,
            coordinate=coordinate,
            app=app,
            button=button,
        )
    except ConfirmationError as exc:
        return {"ok": False, "error": str(exc)}


def desktop_type(
    text: str,
    app: str | None = None,
    confirm: bool = False,
) -> dict:
    """Type text into the focused field."""
    if not confirm:
        try:
            approved = confirm_action(
                risk_level=DESKTOP_RISK_LEVELS.get("type", "medium"),
                description="type text",
                app=app or "desktop",
                action="type",
            )
        except ConfirmationError as exc:
            return {"ok": False, "error": str(exc)}
        if not approved:
            return {"ok": False, "error": "Cancelled by user"}

    try:
        return type_text(text=text, app=app)
    except ConfirmationError as exc:
        return {"ok": False, "error": str(exc)}


def desktop_key(
    keys: str,
    app: str | None = None,
    confirm: bool = False,
) -> dict:
    """Press a key combination."""
    if not confirm:
        try:
            approved = confirm_action(
                risk_level=DESKTOP_RISK_LEVELS.get("key", "high"),
                description=f"press keys {keys}",
                app=app or "desktop",
                action="key",
            )
        except ConfirmationError as exc:
            return {"ok": False, "error": str(exc)}
        if not approved:
            return {"ok": False, "error": "Cancelled by user"}

    try:
        return press_keys(keys=keys, app=app)
    except ConfirmationError as exc:
        return {"ok": False, "error": str(exc)}


def desktop_scroll(
    direction: str,
    amount: int = 3,
    app: str | None = None,
) -> dict:
    """Scroll in the target app."""
    try:
        amount = validate_parameter("amount", amount, int, min_value=1, max_value=100)
    except ConfirmationError as exc:
        return {"ok": False, "error": str(exc)}

    try:
        return scroll(direction=direction, amount=amount, app=app)
    except ConfirmationError as exc:
        return {"ok": False, "error": str(exc)}


def desktop_drag(
    from_element: int | None = None,
    from_coordinate: list | None = None,
    to_element: int | None = None,
    to_coordinate: list | None = None,
    app: str | None = None,
    confirm: bool = False,
) -> dict:
    """Drag from one point to another."""
    try:
        from_coordinate = validate_coordinates(from_coordinate) if from_coordinate else None
    except ConfirmationError as exc:
        return {"ok": False, "error": str(exc)}
    try:
        to_coordinate = validate_coordinates(to_coordinate) if to_coordinate else None
    except ConfirmationError as exc:
        return {"ok": False, "error": str(exc)}
    if from_coordinate:
        try:
            from_coordinate = list(validate_coordinate_bounds(from_coordinate[0], from_coordinate[1]))
        except ValueError as exc:
            return {"ok": False, "error": str(exc)}
    if to_coordinate:
        try:
            to_coordinate = list(validate_coordinate_bounds(to_coordinate[0], to_coordinate[1]))
        except ValueError as exc:
            return {"ok": False, "error": str(exc)}
    target = f"{app or 'frontmost'}"
    if not confirm:
        try:
            approved = confirm_action(
                risk_level=DESKTOP_RISK_LEVELS.get("drag", "high"),
                description=f"drag on {target}",
                app=app or "desktop",
                action="drag",
            )
        except ConfirmationError as exc:
            return {"ok": False, "error": str(exc)}
        if not approved:
            return {"ok": False, "error": "Cancelled by user"}

    try:
        return drag(
            from_element=from_element,
            from_coordinate=from_coordinate,
            to_element=to_element,
            to_coordinate=to_coordinate,
            app=app,
        )
    except ConfirmationError as exc:
        return {"ok": False, "error": str(exc)}


def desktop_list_apps() -> dict:
    """List running applications."""
    return list_apps()


def desktop_list_windows() -> dict:
    """List open windows."""
    return list_windows()


def desktop_focus_app(app: str, raise_window: bool = False) -> dict:
    """Focus an application."""
    try:
        return focus_app(app=app, raise_window=raise_window)
    except ConfirmationError as exc:
        return {"ok": False, "error": str(exc)}


def desktop_list_backends() -> dict:
    """List available desktop control backends."""
    return {
        "ok": True,
        "backends": list_backends(),
        "active": active_backend(),
    }


# ============================================================================
# Activity service
# ============================================================================

def activity_read_logs(limit: int | None = None) -> dict:
    """Read activity log entries."""
    logs = read_logs(limit)
    return {"ok": True, "logs": logs, "count": len(logs)}


def activity_clear_logs() -> dict:
    """Clear all activity log records."""
    clear_logs()
    return {"ok": True, "message": "Activity logs cleared"}


def activity_get_stats() -> dict:
    """Get activity log statistics."""
    stats = get_log_stats()
    return {"ok": True, "stats": stats}


# ============================================================================
# Chart service
# ============================================================================

def chart_generate(output_path: str | None = None) -> dict:
    """Generate an activity chart SVG."""
    path = generate_chart(output_path)
    return {"ok": True, "message": f"Chart generated: {path}", "path": path}
