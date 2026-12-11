"""Terraform wrapper actions for DeskBridge.

Provides infrastructure as code operations via Terraform CLI.
High-risk actions (apply, destroy) require explicit confirmation.
"""

from __future__ import annotations

import os
import subprocess

from core.security import validate_command_allowed, validate_path_safe


def init(path: str) -> dict:
    """Initialize a Terraform working directory.

    Args:
        path: Terraform project directory path.

    Returns:
        Dict with "ok" and "message" or "error".
    """
    try:
        validate_command_allowed("terraform")
        validate_path_safe(path)
    except ValueError as exc:
        return {"ok": False, "error": str(exc)}

    if not os.path.isdir(path):
        return {"ok": False, "error": f"Not a directory: {path}"}

    try:
        result = subprocess.run(
            ["terraform", f"-chdir={path}", "init"],
            check=False,
            capture_output=True,
            text=True,
            timeout=120,
        )
        if result.returncode == 0:
            return {"ok": True, "message": f"Initialized Terraform in {path}"}
        return {"ok": False, "error": result.stderr.strip() or f"terraform exited with code {result.returncode}"}
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "terraform init timed out"}
    except FileNotFoundError:
        return {"ok": False, "error": "Terraform binary not found. Install Terraform and add it to PATH."}
    except OSError as exc:
        return {"ok": False, "error": f"Terraform execution failed: {exc}"}


def plan(path: str) -> dict:
    """Generate and show an execution plan.

    Args:
        path: Terraform project directory path.

    Returns:
        Dict with "ok" and "message" or "error".
    """
    try:
        validate_command_allowed("terraform")
        validate_path_safe(path)
    except ValueError as exc:
        return {"ok": False, "error": str(exc)}

    if not os.path.isdir(path):
        return {"ok": False, "error": f"Not a directory: {path}"}

    try:
        result = subprocess.run(
            ["terraform", f"-chdir={path}", "plan"],
            check=False,
            capture_output=True,
            text=True,
            timeout=300,
        )
        if result.returncode == 0:
            output = result.stdout.strip()
            return {"ok": True, "message": output if output else "Plan generated successfully"}
        return {"ok": False, "error": result.stderr.strip() or f"terraform exited with code {result.returncode}"}
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "terraform plan timed out"}
    except FileNotFoundError:
        return {"ok": False, "error": "Terraform binary not found. Install Terraform and add it to PATH."}
    except OSError as exc:
        return {"ok": False, "error": f"Terraform execution failed: {exc}"}


def apply(path: str, auto_approve: bool = False) -> dict:
    """Apply the execution plan to create or update infrastructure.

    Args:
        path: Terraform project directory path.
        auto_approve: Skip interactive approval.

    Returns:
        Dict with "ok" and "message" or "error".
    """
    try:
        validate_command_allowed("terraform")
        validate_path_safe(path)
    except ValueError as exc:
        return {"ok": False, "error": str(exc)}

    if not os.path.isdir(path):
        return {"ok": False, "error": f"Not a directory: {path}"}

    try:
        cmd = ["terraform", f"-chdir={path}", "apply"]
        if auto_approve:
            cmd.append("-auto-approve")
        result = subprocess.run(
            cmd,
            check=False,
            capture_output=True,
            text=True,
            timeout=600,
        )
        if result.returncode == 0:
            return {"ok": True, "message": f"Applied Terraform changes in {path}"}
        return {"ok": False, "error": result.stderr.strip() or f"terraform exited with code {result.returncode}"}
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "terraform apply timed out"}
    except FileNotFoundError:
        return {"ok": False, "error": "Terraform binary not found. Install Terraform and add it to PATH."}
    except OSError as exc:
        return {"ok": False, "error": f"Terraform execution failed: {exc}"}


def destroy(path: str, auto_approve: bool = False) -> dict:
    """Destroy all managed infrastructure.

    Args:
        path: Terraform project directory path.
        auto_approve: Skip interactive approval.

    Returns:
        Dict with "ok" and "message" or "error".
    """
    try:
        validate_command_allowed("terraform")
        validate_path_safe(path)
    except ValueError as exc:
        return {"ok": False, "error": str(exc)}

    if not os.path.isdir(path):
        return {"ok": False, "error": f"Not a directory: {path}"}

    try:
        cmd = ["terraform", f"-chdir={path}", "destroy"]
        if auto_approve:
            cmd.append("-auto-approve")
        result = subprocess.run(
            cmd,
            check=False,
            capture_output=True,
            text=True,
            timeout=600,
        )
        if result.returncode == 0:
            return {"ok": True, "message": f"Destroyed infrastructure in {path}"}
        return {"ok": False, "error": result.stderr.strip() or f"terraform exited with code {result.returncode}"}
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "terraform destroy timed out"}
    except FileNotFoundError:
        return {"ok": False, "error": "Terraform binary not found. Install Terraform and add it to PATH."}
    except OSError as exc:
        return {"ok": False, "error": f"Terraform execution failed: {exc}"}
