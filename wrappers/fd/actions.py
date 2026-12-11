"""fd wrapper actions for DeskBridge.

Provides file and directory search by name pattern
via the fd command-line interface.
"""

from __future__ import annotations

import subprocess

from core.security import validate_path_safe


def find(pattern: str, path: str, entry_type: str = "f") -> dict:
    """Find files or directories matching a name pattern using fd.

    Args:
        pattern: File name pattern (regex).
        path: Directory path to search.
        entry_type: Entry type filter (f=file, d=directory, l=symlink).

    Returns:
        Dict with "ok" and "message" or "error".
    """
    try:
        validate_path_safe(path)
    except ValueError as exc:
        return {"ok": False, "error": str(exc)}

    valid_types = {"f", "d", "l"}
    if entry_type not in valid_types:
        return {"ok": False, "error": f"Invalid type '{entry_type}'. Allowed: {sorted(valid_types)}"}

    try:
        result = subprocess.run(
            ["fd", pattern, path, "-t", entry_type],
            check=False,
            capture_output=True,
            text=True,
            timeout=300,
        )
        if result.returncode == 0:
            matches = result.stdout.strip()
            match_count = len([line for line in matches.splitlines() if line]) if matches else 0
            return {
                "ok": True,
                "message": f"Found {match_count} {entry_type}(s) matching '{pattern}' in {path}",
            }
        if result.returncode == 1:
            return {"ok": True, "message": f"No matches found for '{pattern}' in {path}"}
        return {"ok": False, "error": result.stderr.strip() or f"fd exited with code {result.returncode}"}
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "fd search timed out"}
    except FileNotFoundError:
        return {"ok": False, "error": "fd binary not found. Install fd and add it to PATH."}
    except OSError as exc:
        return {"ok": False, "error": f"fd execution failed: {exc}"}
