"""GnuPG wrapper actions for DeskBridge.

Provides encryption, decryption, and signing via GnuPG CLI.
High-risk actions (encrypt, decrypt) handle sensitive data and require explicit confirmation.
"""

from __future__ import annotations

import os
import subprocess

from core.security import validate_command_allowed, validate_path_safe


def encrypt(input_file: str, recipient: str, output_file: str) -> dict:
    """Encrypt a file for a recipient using GnuPG.

    Args:
        input_file: Path to the input file to encrypt.
        recipient: Recipient key ID or email.
        output_file: Path to the output encrypted file.

    Returns:
        Dict with "ok" and "message" or "error".
    """
    try:
        validate_command_allowed("gpg")
        validate_path_safe(input_file)
        validate_path_safe(output_file)
    except ValueError as exc:
        return {"ok": False, "error": str(exc)}

    if not os.path.exists(input_file):
        return {"ok": False, "error": f"Input file not found: {input_file}"}

    try:
        result = subprocess.run(
            [
                "gpg",
                "--encrypt",
                "--recipient", recipient,
                "--output", output_file,
                input_file,
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=300,
        )
        if result.returncode == 0:
            return {"ok": True, "message": f"Encrypted {input_file} for {recipient} -> {output_file}"}
        return {"ok": False, "error": result.stderr.strip() or f"gpg exited with code {result.returncode}"}
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "gpg encrypt timed out"}
    except FileNotFoundError:
        return {"ok": False, "error": "GnuPG binary not found. Install GnuPG and add it to PATH."}
    except OSError as exc:
        return {"ok": False, "error": f"GnuPG execution failed: {exc}"}


def decrypt(input_file: str, output_file: str) -> dict:
    """Decrypt an encrypted file using GnuPG.

    Args:
        input_file: Path to the input encrypted file.
        output_file: Path to the output decrypted file.

    Returns:
        Dict with "ok" and "message" or "error".
    """
    try:
        validate_command_allowed("gpg")
        validate_path_safe(input_file)
        validate_path_safe(output_file)
    except ValueError as exc:
        return {"ok": False, "error": str(exc)}

    if not os.path.exists(input_file):
        return {"ok": False, "error": f"Input file not found: {input_file}"}

    try:
        result = subprocess.run(
            [
                "gpg",
                "--decrypt",
                "--output", output_file,
                input_file,
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=300,
        )
        if result.returncode == 0:
            return {"ok": True, "message": f"Decrypted {input_file} -> {output_file}"}
        return {"ok": False, "error": result.stderr.strip() or f"gpg exited with code {result.returncode}"}
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "gpg decrypt timed out"}
    except FileNotFoundError:
        return {"ok": False, "error": "GnuPG binary not found. Install GnuPG and add it to PATH."}
    except OSError as exc:
        return {"ok": False, "error": f"GnuPG execution failed: {exc}"}


def list_keys() -> dict:
    """List available public keys using GnuPG.

    Returns:
        Dict with "ok" and "message" or "error".
    """
    try:
        validate_command_allowed("gpg")
    except ValueError as exc:
        return {"ok": False, "error": str(exc)}

    try:
        result = subprocess.run(
            ["gpg", "--list-keys"],
            check=False,
            capture_output=True,
            text=True,
            timeout=30,
        )
        if result.returncode == 0:
            output = result.stdout.strip()
            return {"ok": True, "message": output if output else "No keys found"}
        return {"ok": False, "error": result.stderr.strip() or f"gpg exited with code {result.returncode}"}
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "gpg list-keys timed out"}
    except FileNotFoundError:
        return {"ok": False, "error": "GnuPG binary not found. Install GnuPG and add it to PATH."}
    except OSError as exc:
        return {"ok": False, "error": f"GnuPG execution failed: {exc}"}
