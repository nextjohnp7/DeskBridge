"""MuseScore wrapper actions for DeskBridge.

Provides music score conversion via MuseScore CLI.
"""

from __future__ import annotations

import os
import subprocess

from core.security import validate_path_safe


def convert(input_file: str, output_file: str, format: str = "pdf") -> dict:
    """Convert a MuseScore file to another format using MuseScore CLI.

    Args:
        input_file: Path to the input MuseScore file (.mscz).
        output_file: Path to the output file.
        format: Output format (pdf, midi, mp3).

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

    valid_formats = {"pdf", "midi", "mp3"}
    if format not in valid_formats:
        return {"ok": False, "error": f"Invalid format '{format}'. Allowed: {sorted(valid_formats)}"}

    try:
        result = subprocess.run(
            [
                "musescore",
                input_file,
                "-o", output_file,
            ],
            capture_output=True,
            text=True,
            timeout=300,
            check=False,
        )
        if result.returncode == 0:
            return {"ok": True, "message": f"Converted {input_file} to {output_file} ({format})"}
        return {"ok": False, "error": result.stderr.strip() or f"MuseScore exited with code {result.returncode}"}
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "MuseScore conversion timed out"}
    except FileNotFoundError:
        return {"ok": False, "error": "MuseScore binary not found. Install MuseScore and add it to PATH."}
    except OSError as exc:
        return {"ok": False, "error": f"MuseScore execution failed: {exc}"}
