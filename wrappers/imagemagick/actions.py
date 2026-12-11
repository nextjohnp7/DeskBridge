"""ImageMagick wrapper actions for DeskBridge.

Provides image conversion, resizing, and cropping
via the ImageMagick command-line interface.
"""

from __future__ import annotations

import os
import subprocess

from core.security import validate_path_safe


def convert(input_file: str, output_file: str) -> dict:
    """Convert an image to a different format using ImageMagick.

    Args:
        input_file: Path to the input image file.
        output_file: Path to the output image file.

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
                "magick",
                input_file,
                output_file,
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=300,
        )
        if result.returncode == 0:
            return {"ok": True, "message": f"Converted {input_file} to {output_file}"}
        return {"ok": False, "error": result.stderr.strip() or f"ImageMagick exited with code {result.returncode}"}
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "ImageMagick conversion timed out"}
    except FileNotFoundError:
        return {"ok": False, "error": "ImageMagick binary not found. Install ImageMagick and add it to PATH."}
    except OSError as exc:
        return {"ok": False, "error": f"ImageMagick execution failed: {exc}"}


def resize(input_file: str, output_file: str, geometry: str = "800x600") -> dict:
    """Resize an image to specified dimensions using ImageMagick.

    Args:
        input_file: Path to the input image file.
        output_file: Path to the output image file.
        geometry: Resize geometry string (e.g. 800x600, 50%).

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
                "magick",
                input_file,
                "-resize", geometry,
                output_file,
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=300,
        )
        if result.returncode == 0:
            return {"ok": True, "message": f"Resized {input_file} to {geometry} -> {output_file}"}
        return {"ok": False, "error": result.stderr.strip() or f"ImageMagick exited with code {result.returncode}"}
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "ImageMagick resize timed out"}
    except FileNotFoundError:
        return {"ok": False, "error": "ImageMagick binary not found. Install ImageMagick and add it to PATH."}
    except OSError as exc:
        return {"ok": False, "error": f"ImageMagick execution failed: {exc}"}


def crop(input_file: str, output_file: str, geometry: str = "400x300+10+10") -> dict:
    """Crop an image to specified dimensions using ImageMagick.

    Args:
        input_file: Path to the input image file.
        output_file: Path to the output image file.
        geometry: Crop geometry string (e.g. 400x300+10+10).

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
                "magick",
                input_file,
                "-crop", geometry,
                output_file,
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=300,
        )
        if result.returncode == 0:
            return {"ok": True, "message": f"Cropped {input_file} to {geometry} -> {output_file}"}
        return {"ok": False, "error": result.stderr.strip() or f"ImageMagick exited with code {result.returncode}"}
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "ImageMagick crop timed out"}
    except FileNotFoundError:
        return {"ok": False, "error": "ImageMagick binary not found. Install ImageMagick and add it to PATH."}
    except OSError as exc:
        return {"ok": False, "error": f"ImageMagick execution failed: {exc}"}
