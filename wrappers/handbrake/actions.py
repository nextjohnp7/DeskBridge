"""HandBrakeCLI wrapper actions for DeskBridge.

Provides video transcoding via HandBrakeCLI.
"""

from __future__ import annotations

import os
import subprocess

from core.security import validate_path_safe


def transcode(input_file: str, output_file: str, preset: str = "Fast 1080p30") -> dict:
    """Transcode a video file using HandBrakeCLI.

    Args:
        input_file: Path to the input video file.
        output_file: Path to the output video file.
        preset: HandBrake preset name.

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

    valid_presets = {
        "Fast 1080p30", "HQ 1080p30", "Fast 720p30", "HQ 720p30",
        "Fast 480p30", "HQ 480p30", "Fast 1080p60", "HQ 1080p60",
    }
    if preset not in valid_presets:
        return {"ok": False, "error": f"Invalid preset '{preset}'. Allowed: {sorted(valid_presets)}"}

    try:
        result = subprocess.run(
            [
                "HandBrakeCLI",
                "-i", input_file,
                "-o", output_file,
                "--preset", preset,
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=3600,
        )
        if result.returncode == 0:
            return {"ok": True, "message": f"Transcoded {input_file} to {output_file} using preset '{preset}'"}
        return {"ok": False, "error": result.stderr.strip() or f"HandBrakeCLI exited with code {result.returncode}"}
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "HandBrakeCLI transcode timed out"}
    except FileNotFoundError:
        return {"ok": False, "error": "HandBrakeCLI binary not found. Install HandBrake and add HandBrakeCLI to PATH."}
    except OSError as exc:
        return {"ok": False, "error": f"HandBrakeCLI execution failed: {exc}"}
