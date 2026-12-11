"""Docker wrapper actions for DeskBridge.

Provides container and image management via Docker CLI.
High-risk actions (stop, rm) require explicit confirmation.
"""

from __future__ import annotations

import subprocess

from core.security import validate_command_allowed


def ps() -> dict:
    """List running Docker containers.

    Returns:
        Dict with "ok" and "message" or "error".
    """
    try:
        validate_command_allowed("docker")
    except ValueError as exc:
        return {"ok": False, "error": str(exc)}

    try:
        result = subprocess.run(
            ["docker", "ps", "--format", "{{.Names}}\t{{.Status}}\t{{.Ports}}"],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        if result.returncode == 0:
            output = result.stdout.strip()
            return {"ok": True, "message": output if output else "No running containers"}
        return {"ok": False, "error": result.stderr.strip() or f"docker exited with code {result.returncode}"}
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "docker ps timed out"}
    except FileNotFoundError:
        return {"ok": False, "error": "Docker binary not found. Install Docker and add it to PATH."}
    except OSError as exc:
        return {"ok": False, "error": f"Docker execution failed: {exc}"}


def images() -> dict:
    """List Docker images.

    Returns:
        Dict with "ok" and "message" or "error".
    """
    try:
        validate_command_allowed("docker")
    except ValueError as exc:
        return {"ok": False, "error": str(exc)}

    try:
        result = subprocess.run(
            ["docker", "images", "--format", "{{.Repository}}\t{{.Tag}}\t{{.Size}}"],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        if result.returncode == 0:
            output = result.stdout.strip()
            return {"ok": True, "message": output if output else "No images found"}
        return {"ok": False, "error": result.stderr.strip() or f"docker exited with code {result.returncode}"}
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "docker images timed out"}
    except FileNotFoundError:
        return {"ok": False, "error": "Docker binary not found. Install Docker and add it to PATH."}
    except OSError as exc:
        return {"ok": False, "error": f"Docker execution failed: {exc}"}


def stop(container: str) -> dict:
    """Stop a running Docker container.

    Args:
        container: Container name or ID to stop.

    Returns:
        Dict with "ok" and "message" or "error".
    """
    try:
        validate_command_allowed("docker")
    except ValueError as exc:
        return {"ok": False, "error": str(exc)}

    try:
        result = subprocess.run(
            ["docker", "stop", container],
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        if result.returncode == 0:
            return {"ok": True, "message": f"Stopped container '{container}'"}
        return {"ok": False, "error": result.stderr.strip() or f"docker exited with code {result.returncode}"}
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": f"docker stop '{container}' timed out"}
    except FileNotFoundError:
        return {"ok": False, "error": "Docker binary not found. Install Docker and add it to PATH."}
    except OSError as exc:
        return {"ok": False, "error": f"Docker execution failed: {exc}"}


def rm(container: str, force: bool = False) -> dict:
    """Remove a Docker container.

    Args:
        container: Container name or ID to remove.
        force: Force removal if container is running.

    Returns:
        Dict with "ok" and "message" or "error".
    """
    try:
        validate_command_allowed("docker")
    except ValueError as exc:
        return {"ok": False, "error": str(exc)}

    try:
        cmd = ["docker", "rm"]
        if force:
            cmd.append("-f")
        cmd.append(container)
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        if result.returncode == 0:
            return {"ok": True, "message": f"Removed container '{container}'"}
        return {"ok": False, "error": result.stderr.strip() or f"docker exited with code {result.returncode}"}
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": f"docker rm '{container}' timed out"}
    except FileNotFoundError:
        return {"ok": False, "error": "Docker binary not found. Install Docker and add it to PATH."}
    except OSError as exc:
        return {"ok": False, "error": f"Docker execution failed: {exc}"}
