"""Actual actions for the GIMP wrapper."""

import os
import subprocess

from core.security import validate_path_safe

MAX_PATH_LENGTH = 500


def export_image(input_path: str, output_path: str) -> dict:
    """Export a GIMP image to an output file using GIMP batch mode.

    Returns a dictionary with key 'ok' (bool) and 'message' or 'error'.
    """
    if not isinstance(input_path, str) or not input_path:
        return {"ok": False, "error": "input_path must be a non-empty string"}
    if not isinstance(output_path, str) or not output_path:
        return {"ok": False, "error": "output_path must be a non-empty string"}
    if len(input_path) > MAX_PATH_LENGTH:
        return {
            "ok": False,
            "error": (
                f"input_path too long ({len(input_path)} chars). "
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
        input_path = validate_path_safe(input_path)
    except ValueError as exc:
        return {"ok": False, "error": str(exc)}
    try:
        output_path = validate_path_safe(output_path)
    except ValueError as exc:
        return {"ok": False, "error": str(exc)}

    if not os.path.exists(input_path):
        return {"ok": False, "error": f"Input file not found: {input_path}"}

    script = (
        '(let* ((image (car (gimp-file-load RUN-NONINTERACTIVE "'
        + input_path + '" "' + input_path + '")))'
        + ' (drawable (car (gimp-image-get-active-layer image))))'
        + ' (gimp-file-save RUN-NONINTERACTIVE image drawable "'
        + output_path + '" "' + output_path + '"))'
        + ' (gimp-quit 0))'
    )

    cmd = [
        "gimp",
        "-i",
        "-b",
        script,
    ]

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=False,
            timeout=120,
        )
        if result.returncode == 0:
            return {
                "ok": True,
                "message": f"Export complete: {output_path}",
                "stdout": result.stdout,
            }
        return {
            "ok": False,
            "error": f"GIMP failed (code {result.returncode})",
            "stderr": result.stderr,
        }
    except FileNotFoundError:
        return {
            "ok": False,
            "error": "GIMP is not installed or not in PATH",
        }
    except subprocess.TimeoutExpired:
        return {
            "ok": False,
            "error": "Export exceeded time limit (120 seconds)",
        }