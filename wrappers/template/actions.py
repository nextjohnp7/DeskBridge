"""Template actions for a new desktop application wrapper.

Replace this file with real implementation for your target application.
Each function must return {"ok": bool, "message": str} or
{"ok": False, "error": str}.
"""

from __future__ import annotations

import os
from typing import Any

from core.security import validate_path_safe


def example_action(input_file: str, output_file: str) -> dict:
    """Example action that copies input to output.

    Replace this with actual application control logic.

    Args:
        input_file: Path to the input file.
        output_file: Path to the output file.

    Returns:
        Dict with "ok" and "message" or "error".
    """
    try:
        validate_path_safe(input_file)
        validate_path_safe(output_file)
    except ValueError as exc:
        return {"ok": False, "error": str(exc)}

    if not os.path.exists(input_file):
        return {"ok": False, "error": f"Input file not found: {input_file}"}

    try:
        with open(input_file, "r", encoding="utf-8") as f:
            content = f.read()
        with open(output_file, "w", encoding="utf-8") as f:
            f.write(content)
        return {"ok": True, "message": f"Copied {input_file} to {output_file}"}
    except OSError as exc:
        return {"ok": False, "error": f"File operation failed: {exc}"}


def placeholder_action(**kwargs: Any) -> dict:
    """Placeholder action that does nothing useful.

    Replace this with a real action for your application.
    """
    return {
        "ok": True,
        "message": f"Placeholder action executed with args: {kwargs}",
    }
