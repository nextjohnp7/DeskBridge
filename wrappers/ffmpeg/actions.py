"""FFmpeg wrapper actions for DeskBridge.

Provides video and audio conversion, compression, and extraction
via the FFmpeg command-line interface.
"""

from __future__ import annotations

import os
import subprocess

from core.security import validate_path_safe


def convert(input_file: str, output_file: str, preset: str = "medium") -> dict:
    """Convert a media file to a different format using FFmpeg.

    Args:
        input_file: Path to the input media file.
        output_file: Path to the output media file.
        preset: FFmpeg encoding preset (fast, medium, slow).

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

    valid_presets = {"ultrafast", "superfast", "veryfast", "faster", "fast", "medium", "slow", "slower", "veryslow"}
    if preset not in valid_presets:
        return {"ok": False, "error": f"Invalid preset '{preset}'. Allowed: {sorted(valid_presets)}"}

    try:
        result = subprocess.run(
            [
                "ffmpeg",
                "-i", input_file,
                "-preset", preset,
                "-y",
                output_file,
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=3600,
        )
        if result.returncode == 0:
            return {"ok": True, "message": f"Converted {input_file} to {output_file}"}
        return {"ok": False, "error": result.stderr.strip() or f"FFmpeg exited with code {result.returncode}"}
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "FFmpeg conversion timed out"}
    except FileNotFoundError:
        return {"ok": False, "error": "FFmpeg binary not found. Install FFmpeg and add it to PATH."}
    except OSError as exc:
        return {"ok": False, "error": f"FFmpeg execution failed: {exc}"}


def compress(input_file: str, output_file: str, bitrate: str = "1M") -> dict:
    """Compress a video file by reducing bitrate using FFmpeg.

    Args:
        input_file: Path to the input video file.
        output_file: Path to the output video file.
        bitrate: Target video bitrate (e.g. 1M, 2M, 500k).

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
                "ffmpeg",
                "-i", input_file,
                "-b:v", bitrate,
                "-y",
                output_file,
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=3600,
        )
        if result.returncode == 0:
            return {"ok": True, "message": f"Compressed {input_file} to {output_file} at {bitrate}"}
        return {"ok": False, "error": result.stderr.strip() or f"FFmpeg exited with code {result.returncode}"}
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "FFmpeg compression timed out"}
    except FileNotFoundError:
        return {"ok": False, "error": "FFmpeg binary not found. Install FFmpeg and add it to PATH."}
    except OSError as exc:
        return {"ok": False, "error": f"FFmpeg execution failed: {exc}"}


def extract_audio(input_file: str, output_file: str) -> dict:
    """Extract audio track from a video file using FFmpeg.

    Args:
        input_file: Path to the input video file.
        output_file: Path to the output audio file.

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
                "ffmpeg",
                "-i", input_file,
                "-q:a", "0",
                "-map", "a",
                "-y",
                output_file,
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=3600,
        )
        if result.returncode == 0:
            return {"ok": True, "message": f"Extracted audio from {input_file} to {output_file}"}
        return {"ok": False, "error": result.stderr.strip() or f"FFmpeg exited with code {result.returncode}"}
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "FFmpeg audio extraction timed out"}
    except FileNotFoundError:
        return {"ok": False, "error": "FFmpeg binary not found. Install FFmpeg and add it to PATH."}
    except OSError as exc:
        return {"ok": False, "error": f"FFmpeg execution failed: {exc}"}
