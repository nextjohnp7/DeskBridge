"""ripgrep wrapper actions for DeskBridge.

Provides high-speed text search across files
via the ripgrep (rg) command-line interface.
"""

from __future__ import annotations

import subprocess

from core.security import validate_path_safe


def search(pattern: str, path: str, case_sensitive: bool = False) -> dict:
    """Search for a text pattern in files using ripgrep.

    Args:
        pattern: Search pattern (regex or literal text).
        path: Directory or file path to search.
        case_sensitive: Enable case-sensitive search.

    Returns:
        Dict with "ok" and "message" or "error".
    """
    try:
        validate_path_safe(path)
    except ValueError as exc:
        return {"ok": False, "error": str(exc)}

    try:
        cmd = ["rg", pattern, path]
        if not case_sensitive:
            cmd.insert(1, "-i")
        result = subprocess.run(
            cmd,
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
                "message": f"Found {match_count} match(es) for '{pattern}' in {path}",
            }
        if result.returncode == 1:
            return {"ok": True, "message": f"No matches found for '{pattern}' in {path}"}
        return {"ok": False, "error": result.stderr.strip() or f"ripgrep exited with code {result.returncode}"}
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "ripgrep search timed out"}
    except FileNotFoundError:
        return {"ok": False, "error": "ripgrep binary not found. Install ripgrep and add it to PATH."}
    except OSError as exc:
        return {"ok": False, "error": f"ripgrep execution failed: {exc}"}
