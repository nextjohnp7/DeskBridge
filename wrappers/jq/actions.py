"""jq wrapper actions for DeskBridge.

Provides JSON filtering, transformation, and validation
via the jq command-line interface.
"""

from __future__ import annotations

import os
import subprocess

from core.security import validate_path_safe


def filter_json(input_file: str, expression: str, output_file: str | None = None) -> dict:
    """Filter JSON data using a jq expression.

    Args:
        input_file: Path to the input JSON file.
        expression: jq filter expression (e.g. .name, .items[], .[] | .id).
        output_file: Optional path to write the filtered output.

    Returns:
        Dict with "ok" and "message" or "error".
    """
    try:
        validate_path_safe(input_file)
        if output_file:
            validate_path_safe(output_file)
    except ValueError as exc:
        return {"ok": False, "error": str(exc)}

    if not os.path.exists(input_file):
        return {"ok": False, "error": f"Input file not found: {input_file}"}

    try:
        cmd = ["jq", expression, input_file]
        if output_file:
            with open(output_file, "w", encoding="utf-8"):
                result = subprocess.run(
                    cmd,
                    check=False,
                    capture_output=False,
                    text=True,
                    timeout=300,
                )
        else:
            result = subprocess.run(
                cmd,
                check=False,
                capture_output=True,
                text=True,
                timeout=300,
            )
        if result.returncode == 0:
            if output_file:
                return {"ok": True, "message": f"Filtered {input_file} with '{expression}' -> {output_file}"}
            return {"ok": True, "message": result.stdout.strip()}
        return {"ok": False, "error": result.stderr.strip() or f"jq exited with code {result.returncode}"}
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "jq filter timed out"}
    except FileNotFoundError:
        return {"ok": False, "error": "jq binary not found. Install jq and add it to PATH."}
    except OSError as exc:
        return {"ok": False, "error": f"jq execution failed: {exc}"}


def validate_json(input_file: str) -> dict:
    """Validate that a file contains valid JSON.

    Args:
        input_file: Path to the JSON file to validate.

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
            ["jq", "empty", input_file],
            check=False,
            capture_output=True,
            text=True,
            timeout=300,
        )
        if result.returncode == 0:
            return {"ok": True, "message": f"{input_file} is valid JSON"}
        return {"ok": False, "error": f"{input_file} is not valid JSON: {result.stderr.strip()}"}
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "jq validation timed out"}
    except FileNotFoundError:
        return {"ok": False, "error": "jq binary not found. Install jq and add it to PATH."}
    except OSError as exc:
        return {"ok": False, "error": f"jq execution failed: {exc}"}
