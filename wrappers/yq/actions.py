"""yq wrapper actions for DeskBridge.

Provides YAML/XML configuration evaluation via yq CLI.
"""

from __future__ import annotations

import os
import subprocess

from core.security import validate_path_safe


def eval_yaml(input_file: str, expression: str) -> dict:
    """Evaluate a yq expression against a YAML file.

    Args:
        input_file: Path to the input YAML file.
        expression: yq expression (e.g. .server.port, .database.host).

    Returns:
        Dict with "ok" and "message" or "error".
    """
    try:
        validate_path_safe(input_file)
    except ValueError as exc:
        return {"ok": False, "error": str(exc)}

    if not os.path.exists(input_file):
        return {"ok": False, "error": f"Input file not found: {input_file}"}

    try:
        result = subprocess.run(
            ["yq", expression, input_file],
            check=False,
            capture_output=True,
            text=True,
            timeout=300,
        )
        if result.returncode == 0:
            return {
                "ok": True,
                "message": f"yq '{expression}' on {input_file}: {result.stdout.strip()}",
            }
        return {"ok": False, "error": result.stderr.strip() or f"yq exited with code {result.returncode}"}
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "yq evaluation timed out"}
    except FileNotFoundError:
        return {"ok": False, "error": "yq binary not found. Install yq and add it to PATH."}
    except OSError as exc:
        return {"ok": False, "error": f"yq execution failed: {exc}"}
