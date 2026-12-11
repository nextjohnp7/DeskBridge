"""Git wrapper actions for DeskBridge.

Provides version control operations via Git CLI.
High-risk actions (commit, push) require explicit confirmation.
"""

from __future__ import annotations

import os
import subprocess

from core.security import validate_command_allowed, validate_path_safe


def status(path: str = ".") -> dict:
    """Show the working tree status.

    Args:
        path: Repository path (defaults to current directory).

    Returns:
        Dict with "ok" and "message" or "error".
    """
    try:
        validate_command_allowed("git")
        validate_path_safe(path)
    except ValueError as exc:
        return {"ok": False, "error": str(exc)}

    if not os.path.isdir(path):
        return {"ok": False, "error": f"Not a directory: {path}"}

    try:
        result = subprocess.run(
            ["git", "-C", path, "status", "--short"],
            check=False,
            capture_output=True,
            text=True,
            timeout=30,
        )
        if result.returncode == 0:
            output = result.stdout.strip()
            return {"ok": True, "message": output if output else "Working tree clean"}
        return {"ok": False, "error": result.stderr.strip() or f"git exited with code {result.returncode}"}
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "git status timed out"}
    except FileNotFoundError:
        return {"ok": False, "error": "Git binary not found. Install Git and add it to PATH."}
    except OSError as exc:
        return {"ok": False, "error": f"Git execution failed: {exc}"}


MAX_COMMIT_MESSAGE_LENGTH = 500

def commit(message: str, path: str = ".") -> dict:
    """Commit staged changes with a message.

    Args:
        message: Commit message.
        path: Repository path (defaults to current directory).

    Returns:
        Dict with "ok" and "message" or "error".
    """
    if not isinstance(message, str) or not message:
        return {"ok": False, "error": "Commit message must be a non-empty string"}
    if len(message) > MAX_COMMIT_MESSAGE_LENGTH:
        return {
            "ok": False,
            "error": (
                f"Commit message too long ({len(message)} chars). "
                f"Maximum {MAX_COMMIT_MESSAGE_LENGTH} chars allowed."
            ),
        }

    try:
        validate_command_allowed("git")
        validate_path_safe(path)
    except ValueError as exc:
        return {"ok": False, "error": str(exc)}

    if not os.path.isdir(path):
        return {"ok": False, "error": f"Not a directory: {path}"}

    try:
        result = subprocess.run(
            ["git", "-C", path, "commit", "-m", message],
            check=False,
            capture_output=True,
            text=True,
            timeout=60,
        )
        if result.returncode == 0:
            return {"ok": True, "message": f"Committed changes in {path}"}
        return {"ok": False, "error": result.stderr.strip() or f"git exited with code {result.returncode}"}
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "git commit timed out"}
    except FileNotFoundError:
        return {"ok": False, "error": "Git binary not found. Install Git and add it to PATH."}
    except OSError as exc:
        return {"ok": False, "error": f"Git execution failed: {exc}"}


def pull(path: str = ".") -> dict:
    """Fetch and integrate changes from remote.

    Args:
        path: Repository path (defaults to current directory).

    Returns:
        Dict with "ok" and "message" or "error".
    """
    try:
        validate_command_allowed("git")
        validate_path_safe(path)
    except ValueError as exc:
        return {"ok": False, "error": str(exc)}

    if not os.path.isdir(path):
        return {"ok": False, "error": f"Not a directory: {path}"}

    try:
        result = subprocess.run(
            ["git", "-C", path, "pull"],
            check=False,
            capture_output=True,
            text=True,
            timeout=120,
        )
        if result.returncode == 0:
            return {"ok": True, "message": f"Pulled changes in {path}"}
        return {"ok": False, "error": result.stderr.strip() or f"git exited with code {result.returncode}"}
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "git pull timed out"}
    except FileNotFoundError:
        return {"ok": False, "error": "Git binary not found. Install Git and add it to PATH."}
    except OSError as exc:
        return {"ok": False, "error": f"Git execution failed: {exc}"}


def push(path: str = ".", remote: str = "origin", branch: str = "main") -> dict:
    """Push commits to remote repository.

    Args:
        path: Repository path (defaults to current directory).
        remote: Remote name (default: origin).
        branch: Branch name (default: main).

    Returns:
        Dict with "ok" and "message" or "error".
    """
    try:
        validate_command_allowed("git")
        validate_path_safe(path)
    except ValueError as exc:
        return {"ok": False, "error": str(exc)}

    if not os.path.isdir(path):
        return {"ok": False, "error": f"Not a directory: {path}"}

    try:
        result = subprocess.run(
            ["git", "-C", path, "push", remote, branch],
            check=False,
            capture_output=True,
            text=True,
            timeout=120,
        )
        if result.returncode == 0:
            return {"ok": True, "message": f"Pushed {branch} to {remote} in {path}"}
        return {"ok": False, "error": result.stderr.strip() or f"git exited with code {result.returncode}"}
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "git push timed out"}
    except FileNotFoundError:
        return {"ok": False, "error": "Git binary not found. Install Git and add it to PATH."}
    except OSError as exc:
        return {"ok": False, "error": f"Git execution failed: {exc}"}
