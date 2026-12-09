"""Actual actions for the Blender wrapper."""

import os
import subprocess

from core.security import validate_path_safe

MAX_PATH_LENGTH = 500


def render_scene(file_path: str, output_path: str) -> dict:
    """Render a Blender file using Blender headless mode.

    Returns a dictionary with key 'ok' (bool) and 'message' or 'error'.
    """
    if not isinstance(file_path, str) or not file_path:
        return {"ok": False, "error": "file_path must be a non-empty string"}
    if not isinstance(output_path, str) or not output_path:
        return {"ok": False, "error": "output_path must be a non-empty string"}
    if len(file_path) > MAX_PATH_LENGTH:
        return {
            "ok": False,
            "error": (
                f"file_path too long ({len(file_path)} chars). "
                f"Maximum {MAX_PATH_LENGTH} chars allowed."
            ),
        }
    if len(output_path) > MAX_PATH_LENGTH:
        return {
            "ok": False,
            "error": (
                f"output_path too long ({len(output_path)} chars). "
                f"Maximum {MAX_PATH_LENGTH} chars allowed."
            ),
        }
    try:
        file_path = validate_path_safe(file_path)
    except ValueError as exc:
        return {"ok": False, "error": str(exc)}
    try:
        output_path = validate_path_safe(output_path)
    except ValueError as exc:
        return {"ok": False, "error": str(exc)}

    if not os.path.exists(file_path):
        return {"ok": False, "error": f"Blender file not found: {file_path}"}

    # Blender headless command for rendering
    cmd = [
        "blender",
        "--background",
        file_path,
        "--render-output",
        output_path,
        "--render-animation",
    ]

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=False,
            timeout=300,
        )
        if result.returncode == 0:
            return {
                "ok": True,
                "message": f"Render complete: {output_path}",
                "stdout": result.stdout,
            }
        return {
            "ok": False,
            "error": f"Blender failed (code {result.returncode})",
            "stderr": result.stderr,
        }
    except FileNotFoundError:
        return {
            "ok": False,
            "error": "Blender is not installed or not in PATH",
        }
    except subprocess.TimeoutExpired:
        return {
            "ok": False,
            "error": "Render exceeded time limit (300 seconds)",
        }