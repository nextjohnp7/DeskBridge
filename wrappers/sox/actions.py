"""SoX wrapper actions for DeskBridge.

Provides audio processing via SoX (Sound eXchange) CLI:
merge tracks, resample, apply effects.
"""

from __future__ import annotations

import os
import subprocess

from core.security import validate_path_safe


def merge(inputs: str, output: str) -> dict:
    """Merge multiple audio tracks into one file using SoX.

    Args:
        inputs: Comma-separated list of input audio file paths.
        output: Path to the output merged audio file.

    Returns:
        Dict with "ok" and "message" or "error".
    """
    try:
        validate_path_safe(output)
        input_list = [p.strip() for p in inputs.split(",") if p.strip()]
        for inp in input_list:
            validate_path_safe(inp)
    except ValueError as exc:
        return {"ok": False, "error": str(exc)}

    if not input_list:
        return {"ok": False, "error": "No input files specified"}

    for inp in input_list:
        if not os.path.exists(inp):
            return {"ok": False, "error": f"Input file not found: {inp}"}

    try:
        result = subprocess.run(
            ["sox"] + input_list + [output],
            capture_output=True,
            text=True,
            timeout=300,
            check=False,
        )
        if result.returncode == 0:
            return {"ok": True, "message": f"Merged {len(input_list)} track(s) into {output}"}
        return {"ok": False, "error": result.stderr.strip() or f"SoX exited with code {result.returncode}"}
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "SoX merge timed out"}
    except FileNotFoundError:
        return {"ok": False, "error": "SoX binary not found. Install SoX and add it to PATH."}
    except OSError as exc:
        return {"ok": False, "error": f"SoX execution failed: {exc}"}


def resample(input_file: str, output: str, rate: str = "44100") -> dict:
    """Change the sample rate of an audio file using SoX.

    Args:
        input_file: Path to the input audio file.
        output: Path to the output audio file.
        rate: Target sample rate (e.g. 44100, 48000).

    Returns:
        Dict with "ok" and "message" or "error".
    """
    try:
        validate_path_safe(input_file)
        validate_path_safe(output)
    except ValueError as exc:
        return {"ok": False, "error": str(exc)}

    if not os.path.exists(input_file):
        return {"ok": False, "error": f"Input file not found: {input_file}"}

    valid_rates = {"8000", "11025", "16000", "22050", "32000", "44100", "48000", "96000", "192000"}
    if rate not in valid_rates:
        return {"ok": False, "error": f"Invalid sample rate '{rate}'. Allowed: {sorted(valid_rates)}"}

    try:
        result = subprocess.run(
            ["sox", input_file, output, "rate", rate],
            capture_output=True,
            text=True,
            timeout=300,
            check=False,
        )
        if result.returncode == 0:
            return {"ok": True, "message": f"Resampled {input_file} to {rate} Hz -> {output}"}
        return {"ok": False, "error": result.stderr.strip() or f"SoX exited with code {result.returncode}"}
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "SoX resample timed out"}
    except FileNotFoundError:
        return {"ok": False, "error": "SoX binary not found. Install SoX and add it to PATH."}
    except OSError as exc:
        return {"ok": False, "error": f"SoX execution failed: {exc}"}
