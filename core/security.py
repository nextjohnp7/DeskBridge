"""Security utilities for DeskBridge.

Provides sandboxing and validation utilities to make desktop control safer:

- Path traversal protection for file arguments
- Command allowlist for subprocess execution
- Execution timeout limits
- Screen coordinate bounds validation
- Rate limiting for risky desktop actions

All functions in this module are designed to be called *before* any
potentially dangerous operation.
"""

from __future__ import annotations

import os
import re
import time
from typing import Any


# --- Path traversal protection ---

_FORBIDDEN_PATH_SEGMENTS = {"..", "~"}
_FORBIDDEN_PREFIXES = ("/", "C:\\", "D:\\", "E:\\", "\\\\")


def validate_path_safe(
    path: str,
    allowed_base_dirs: list[str] | None = None,
) -> str:
    """Validate that a file path is safe from traversal attacks.

    Args:
        path: The file path to validate.
        allowed_base_dirs: Optional list of base directories the path
            must be inside. If None, only traversal characters are checked.

    Returns:
        The sanitized path if valid.

    Raises:
        ValueError: If the path contains traversal sequences or escapes
            the allowed base directories.
    """
    if not isinstance(path, str) or not path:
        raise ValueError("Path must be a non-empty string")

    # Normalize path separators
    normalized = path.replace("\\", "/")

    # Check for forbidden segments
    segments = normalized.split("/")
    for seg in segments:
        if seg in _FORBIDDEN_PATH_SEGMENTS:
            raise ValueError(
                f"Path traversal detected: forbidden segment '{seg}' in {path!r}"
            )

    # Check for absolute paths when base dirs are required
    if allowed_base_dirs:
        base_dirs = [d.replace("\\", "/") for d in allowed_base_dirs]
        path_lower = normalized.lower()
        matched = False
        for base in base_dirs:
            base_lower = base.lower()
            if path_lower.startswith(base_lower + "/") or path_lower == base_lower:
                matched = True
                break
        if not matched:
            raise ValueError(
                f"Path {path!r} is not within allowed directories: {allowed_base_dirs}"
            )

    return path


def sanitize_file_args(args: dict) -> dict:
    """Redact sensitive file path values in args for logging.

    Returns a copy with file-related values replaced by "[REDACTED]".
    """
    sensitive_keys = {
        "file", "path", "input", "output", "source", "destination",
        "filename", "filepath", "document", "template",
    }
    sanitized: dict[str, Any] = {}
    for key, value in args.items():
        if key.lower() in sensitive_keys:
            sanitized[key] = "[REDACTED]"
        elif isinstance(value, dict):
            sanitized[key] = sanitize_file_args(value)
        elif isinstance(value, list):
            sanitized[key] = [
                sanitize_file_args(item) if isinstance(item, dict) else item
                for item in value
            ]
        else:
            sanitized[key] = value
    return sanitized


# --- Command allowlist ---

# Commands that are explicitly blocked from execution via subprocess.
BLOCKED_COMMANDS: set[str] = {
    "rm", "del", "erase", "format", "fdisk", "mkfs", "shutdown",
    "reboot", "halt", "init", "systemctl", "service", "netstat",
    "iptables", "reg", "regedit", "taskkill", "powershell", "cmd",
    "wmic", "bcdedit", "diskpart",
}

# Commands that are explicitly allowed (whitelist approach for subprocess).
ALLOWED_COMMANDS: set[str] = {
    "blender", "gimp", "inkscape", "libreoffice", "ffmpeg", "obs",
    "python", "pip",
    "magick", "convert",
    "pandoc",
    "jq",
    "rg",
    "fd",
    "yq",
    "exiftool",
    "dot",
    "HandBrakeCLI",
    "yt-dlp",
    "sox",
    "musescore",
    "vlc",
    "docker",
    "git",
    "terraform",
    "gpg",
    "clamscan",
}


def validate_command_allowed(command: str) -> str:
    """Validate that a command is allowed to run.

    Uses a whitelist approach: only commands in ALLOWED_COMMANDS are
    permitted, and commands in BLOCKED_COMMANDS are explicitly denied.

    Args:
        command: The command name (first token) to validate.

    Returns:
        The command name if valid.

    Raises:
        ValueError: If the command is blocked or not in the allowlist.
    """
    if not isinstance(command, str) or not command:
        raise ValueError("Command must be a non-empty string")

    base = os.path.basename(command).lower()

    if base in BLOCKED_COMMANDS:
        raise ValueError(
            f"Command '{command}' is on the security block list"
        )

    if ALLOWED_COMMANDS and base not in ALLOWED_COMMANDS:
        raise ValueError(
            f"Command '{command}' is not in the allowed command list. "
            f"Allowed: {sorted(ALLOWED_COMMANDS)}"
        )

    return command


# --- Execution timeout ---

DEFAULT_TIMEOUT_SECONDS = 300  # 5 minutes max for any wrapper action


def validate_timeout(timeout: int | None) -> int:
    """Validate and clamp an execution timeout.

    Args:
        timeout: Requested timeout in seconds, or None for default.

    Returns:
        A valid timeout value (clamped to 1-3600 seconds).
    """
    if timeout is None:
        return DEFAULT_TIMEOUT_SECONDS
    try:
        timeout = int(timeout)
    except (TypeError, ValueError):
        return DEFAULT_TIMEOUT_SECONDS
    return max(1, min(timeout, 3600))


# --- Coordinate bounds ---

DEFAULT_SCREEN_BOUNDS = {"min_x": 0, "min_y": 0, "max_x": 9999, "max_y": 9999}


def validate_coordinate_bounds(
    x: int,
    y: int,
    bounds: dict | None = None,
) -> tuple[int, int]:
    """Validate that coordinates are within screen bounds.

    Args:
        x: X coordinate.
        y: Y coordinate.
        bounds: Optional dict with min_x, min_y, max_x, max_y.

    Returns:
        The validated (x, y) tuple.

    Raises:
        ValueError: If coordinates are out of bounds.
    """
    b = bounds or DEFAULT_SCREEN_BOUNDS
    min_x = b.get("min_x", 0)
    min_y = b.get("min_y", 0)
    max_x = b.get("max_x", 9999)
    max_y = b.get("max_y", 9999)

    if not (min_x <= x <= max_x):
        raise ValueError(
            f"X coordinate {x} out of bounds [{min_x}, {max_x}]"
        )
    if not (min_y <= y <= max_y):
        raise ValueError(
            f"Y coordinate {y} out of bounds [{min_y}, {max_y}]"
        )

    return (x, y)


# --- Rate limiting ---

_RATE_LIMIT_WINDOW = 60  # seconds
_RATE_LIMIT_MAX_CALLS = 30  # max calls per window per app/action

_call_timestamps: dict[str, list[float]] = {}


def check_rate_limit(
    app_name: str,
    action: str,
    max_calls: int = _RATE_LIMIT_MAX_CALLS,
    window: int = _RATE_LIMIT_WINDOW,
) -> bool:
    """Check if an app/action is within rate limits.

    Args:
        app_name: The application name.
        action: The action name.
        max_calls: Maximum calls allowed in the window.
        window: Time window in seconds.

    Returns:
        True if within limits, False if rate limit exceeded.
    """
    key = f"{app_name}:{action}"
    now = time.time()

    # Clean old timestamps
    if key in _call_timestamps:
        _call_timestamps[key] = [
            t for t in _call_timestamps[key] if now - t < window
        ]
    else:
        _call_timestamps[key] = []

    if len(_call_timestamps[key]) >= max_calls:
        return False

    _call_timestamps[key].append(now)
    return True


def reset_rate_limits() -> None:
    """Reset all rate limit counters (mainly for testing)."""
    _call_timestamps.clear()
