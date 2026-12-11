"""VLC wrapper actions for DeskBridge.

Provides media playback control and video snapshots via VLC CLI.
"""

from __future__ import annotations

import os
import subprocess

from core.security import validate_path_safe


def snapshot(input_file: str, output_file: str, timestamp: str = "30") -> dict:
    """Take a snapshot from a video file at a specific timestamp using VLC.

    Args:
        input_file: Path to the input video file.
        output_file: Path to the output snapshot image file.
        timestamp: Timestamp in seconds (e.g. 30, 1:30).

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
                "vlc",
                input_file,
                "--video-filter=scene",
                "--scene-format=png",
                f"--start-time={timestamp}",
                f"--stop-time={timestamp}",
                "--scene-replace",
                f"--snapshot-path={output_file}",
                "--vlm-conf=none",
                "--intf=dummy",
                "vlc://quit",
            ],
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
        )
        if result.returncode == 0:
            return {"ok": True, "message": f"Snapshot taken from {input_file} at {timestamp}s -> {output_file}"}
        return {"ok": False, "error": result.stderr.strip() or f"VLC exited with code {result.returncode}"}
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "VLC snapshot timed out"}
    except FileNotFoundError:
        return {"ok": False, "error": "VLC binary not found. Install VLC and add it to PATH."}
    except OSError as exc:
        return {"ok": False, "error": f"VLC execution failed: {exc}"}


def play(input_file: str) -> dict:
    """Play a media file using VLC CLI.

    Args:
        input_file: Path to the input media file.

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
            ["vlc", input_file, "--intf=dummy", "--play-and-exit"],
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
        )
        if result.returncode == 0:
            return {"ok": True, "message": f"Played {input_file} via VLC"}
        return {"ok": False, "error": result.stderr.strip() or f"VLC exited with code {result.returncode}"}
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "VLC playback timed out"}
    except FileNotFoundError:
        return {"ok": False, "error": "VLC binary not found. Install VLC and add it to PATH."}
    except OSError as exc:
        return {"ok": False, "error": f"VLC execution failed: {exc}"}
