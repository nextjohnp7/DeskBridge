"""yt-dlp wrapper actions for DeskBridge.

Provides video and audio download from web platforms
via the yt-dlp command-line interface.
"""

from __future__ import annotations

import subprocess

from core.security import validate_path_safe


def download(url: str, output: str, format: str = "best") -> dict:
    """Download video or audio from a URL using yt-dlp.

    Args:
        url: URL of the video or audio to download.
        output: Output file path template.
        format: Format selector (e.g. best, worst, mp4).

    Returns:
        Dict with "ok" and "message" or "error".
    """
    try:
        if output:
            validate_path_safe(output)
    except ValueError as exc:
        return {"ok": False, "error": str(exc)}

    if not url or not url.startswith(("http://", "https://")):
        return {"ok": False, "error": "URL must start with http:// or https://"}

    try:
        result = subprocess.run(
            [
                "yt-dlp",
                "-f", format,
                "-o", output,
                url,
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=3600,
        )
        if result.returncode == 0:
            return {"ok": True, "message": f"Downloaded {url} to {output}"}
        return {"ok": False, "error": result.stderr.strip() or f"yt-dlp exited with code {result.returncode}"}
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "yt-dlp download timed out"}
    except FileNotFoundError:
        return {"ok": False, "error": "yt-dlp binary not found. Install yt-dlp and add it to PATH."}
    except OSError as exc:
        return {"ok": False, "error": f"yt-dlp execution failed: {exc}"}


def extract_audio(url: str, output: str, audio_format: str = "mp3") -> dict:
    """Download and extract audio only from a video URL using yt-dlp.

    Args:
        url: URL of the video to extract audio from.
        output: Output audio file path template.
        audio_format: Audio format (e.g. mp3, m4a, opus).

    Returns:
        Dict with "ok" and "message" or "error".
    """
    try:
        if output:
            validate_path_safe(output)
    except ValueError as exc:
        return {"ok": False, "error": str(exc)}

    if not url or not url.startswith(("http://", "https://")):
        return {"ok": False, "error": "URL must start with http:// or https://"}

    valid_audio_formats = {"mp3", "m4a", "opus", "flac", "wav", "aac"}
    if audio_format not in valid_audio_formats:
        return {"ok": False, "error": f"Invalid audio format '{audio_format}'. Allowed: {sorted(valid_audio_formats)}"}

    try:
        result = subprocess.run(
            [
                "yt-dlp",
                "-x",
                "--audio-format", audio_format,
                "-o", output,
                url,
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=3600,
        )
        if result.returncode == 0:
            return {"ok": True, "message": f"Extracted audio from {url} to {output} ({audio_format})"}
        return {"ok": False, "error": result.stderr.strip() or f"yt-dlp exited with code {result.returncode}"}
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "yt-dlp audio extraction timed out"}
    except FileNotFoundError:
        return {"ok": False, "error": "yt-dlp binary not found. Install yt-dlp and add it to PATH."}
    except OSError as exc:
        return {"ok": False, "error": f"yt-dlp execution failed: {exc}"}
