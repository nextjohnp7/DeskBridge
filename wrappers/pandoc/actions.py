"""Pandoc wrapper actions for DeskBridge.

Provides document conversion between formats
via the Pandoc command-line interface.
"""

from __future__ import annotations

import os
import subprocess

from core.security import validate_path_safe


def convert(
    input_file: str,
    output_file: str,
    from_format: str = "markdown",
    to_format: str = "html",
) -> dict:
    """Convert a document from one format to another using Pandoc.

    Args:
        input_file: Path to the input document file.
        output_file: Path to the output document file.
        from_format: Source document format (e.g. markdown, docx, html).
        to_format: Target document format (e.g. pdf, html, docx, epub).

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
        result = subprocess.run(
            [
                "pandoc",
                input_file,
                "-f", from_format,
                "-t", to_format,
                "-o", output_file,
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=300,
        )
        if result.returncode == 0:
            return {"ok": True, "message": f"Converted {input_file} ({from_format}) to {output_file} ({to_format})"}
        return {"ok": False, "error": result.stderr.strip() or f"Pandoc exited with code {result.returncode}"}
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "Pandoc conversion timed out"}
    except FileNotFoundError:
        return {"ok": False, "error": "Pandoc binary not found. Install Pandoc and add it to PATH."}
    except OSError as exc:
        return {"ok": False, "error": f"Pandoc execution failed: {exc}"}
