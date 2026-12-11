"""ExifTool wrapper actions for DeskBridge.

Provides metadata reading from images and videos via ExifTool CLI.
"""

from __future__ import annotations

import os
import subprocess

from core.security import validate_path_safe


def read_metadata(input_file: str, tag: str | None = None) -> dict:
    """Read metadata tags from an image or video file using ExifTool.

    Args:
        input_file: Path to the input media file.
        tag: Specific metadata tag to read (optional, reads all if omitted).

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
        cmd = ["exiftool", input_file]
        if tag:
            cmd.insert(1, "-" + tag)
        result = subprocess.run(
            cmd,
            check=False,
            capture_output=True,
            text=True,
            timeout=300,
        )
        if result.returncode == 0:
            output = result.stdout.strip()
            if tag:
                return {"ok": True, "message": f"Tag '{tag}' for {input_file}: {output}"}
            return {"ok": True, "message": f"Metadata for {input_file}:\n{output}"}
        return {"ok": False, "error": result.stderr.strip() or f"ExifTool exited with code {result.returncode}"}
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "ExifTool metadata read timed out"}
    except FileNotFoundError:
        return {"ok": False, "error": "ExifTool binary not found. Install ExifTool and add it to PATH."}
    except OSError as exc:
        return {"ok": False, "error": f"ExifTool execution failed: {exc}"}
