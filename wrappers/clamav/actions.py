"""ClamAV wrapper actions for DeskBridge.

Provides malware scanning via ClamAV CLI.
Medium-risk action (scan with remove) can modify files and requires explicit confirmation.
"""

from __future__ import annotations

import os
import subprocess

from core.security import validate_command_allowed, validate_path_safe


def scan(path: str, remove: bool = False) -> dict:
    """Scan a file or directory for malware using ClamAV.

    Args:
        path: File or directory path to scan.
        remove: Remove infected files (dangerous, requires confirmation).

    Returns:
        Dict with "ok" and "message" or "error".
    """
    try:
        validate_command_allowed("clamscan")
        validate_path_safe(path)
    except ValueError as exc:
        return {"ok": False, "error": str(exc)}

    if not os.path.exists(path):
        return {"ok": False, "error": f"Path not found: {path}"}

    try:
        cmd = ["clamscan", "-r", path]
        if remove:
            cmd.append("--remove")
        result = subprocess.run(
            cmd,
            check=False,
            capture_output=True,
            text=True,
            timeout=600,
        )
        # clamscan returns 0 = no virus, 1 = virus found, 2 = error
        if result.returncode == 0:
            return {"ok": True, "message": f"No malware found in {path}"}
        if result.returncode == 1:
            output = result.stdout.strip()
            return {
                "ok": True,
                "message": f"Malware detected in {path}:\n{output}",
            }
        return {"ok": False, "error": result.stderr.strip() or f"clamscan exited with code {result.returncode}"}
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "clamscan timed out"}
    except FileNotFoundError:
        return {"ok": False, "error": "ClamAV binary not found. Install ClamAV and add clamscan to PATH."}
    except OSError as exc:
        return {"ok": False, "error": f"ClamAV execution failed: {exc}"}
