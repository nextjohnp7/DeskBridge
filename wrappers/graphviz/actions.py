"""Graphviz wrapper actions for DeskBridge.

Provides diagram rendering from DOT graph descriptions via Graphviz CLI.
"""

from __future__ import annotations

import os
import subprocess

from core.security import validate_path_safe


def render(input_file: str, output_file: str, format: str = "svg") -> dict:
    """Render a DOT graph description to an image file using Graphviz.

    Args:
        input_file: Path to the input DOT file.
        output_file: Path to the output image file.
        format: Output format (svg, png, pdf, etc.).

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

    valid_formats = {"svg", "png", "pdf", "jpg", "gif", "ps", "eps"}
    if format not in valid_formats:
        return {"ok": False, "error": f"Invalid format '{format}'. Allowed: {sorted(valid_formats)}"}

    try:
        result = subprocess.run(
            [
                "dot",
                "-T", format,
                "-o", output_file,
                input_file,
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=300,
        )
        if result.returncode == 0:
            return {"ok": True, "message": f"Rendered {input_file} to {output_file} ({format})"}
        return {"ok": False, "error": result.stderr.strip() or f"Graphviz exited with code {result.returncode}"}
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "Graphviz render timed out"}
    except FileNotFoundError:
        return {"ok": False, "error": "Graphviz binary not found. Install Graphviz and add it to PATH."}
    except OSError as exc:
        return {"ok": False, "error": f"Graphviz execution failed: {exc}"}
