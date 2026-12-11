"""CLI-Hub: simple registry website for DeskBridge wrappers.

Displays all wrappers available in the wrappers/ directory
and provides CLI commands for using them.
"""

import json
import os
import secrets
import sys
import re
import time
from collections import defaultdict

from flask import Flask, jsonify, render_template, request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.installer import install_wrapper

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WRAPPERS_DIR = os.path.join(BASE_DIR, "wrappers")

# Rate limiting for install endpoint: max 10 installs per 60 seconds per IP.
_HUB_RATE_LIMIT_WINDOW = 60
_HUB_RATE_LIMIT_MAX_CALLS = 10
_hub_call_timestamps: dict[str, list[float]] = defaultdict(list)

# Allowed pattern for wrapper/app names: alphanumeric, underscore, hyphen only.
_HUB_APP_NAME_PATTERN = re.compile(r"^[a-zA-Z0-9_-]+$")


def _validate_hub_app_name(app_name: str) -> str | None:
    """Validate app_name from URL path. Returns error message or None if valid."""
    if not app_name:
        return "App name is required"
    if len(app_name) > 64:
        return "App name too long (max 64 characters)"
    if not _HUB_APP_NAME_PATTERN.match(app_name):
        return (
            "App name may only contain letters, digits, underscores, and hyphens"
        )
    if ".." in app_name or app_name.startswith(".") or app_name.startswith("/"):
        return "App name contains invalid path characters"
    return None


# API key for install endpoint. If DESKBRIDGE_HUB_API_KEY is set, the
# X-API-Key header is required on POST /install/<app_name>. Unset = dev mode,
# no auth required.
_HUB_API_KEY = os.environ.get("DESKBRIDGE_HUB_API_KEY", "")


def _require_api_key():
    """Return a 401 response if API key is required but missing or wrong.

    Returns None when authentication passes (or is not configured).
    """
    if not _HUB_API_KEY:
        return None
    provided = request.headers.get("X-API-Key", "")
    if not secrets.compare_digest(provided, _HUB_API_KEY):
        return (
            jsonify({"ok": False, "error": "Invalid or missing API key"}),
            401,
        )
    return None


def _check_hub_rate_limit(client_ip: str) -> bool:
    now = time.time()
    window_start = now - _HUB_RATE_LIMIT_WINDOW
    timestamps = _hub_call_timestamps[client_ip]
    _hub_call_timestamps[client_ip] = [t for t in timestamps if t > window_start]
    if len(_hub_call_timestamps[client_ip]) >= _HUB_RATE_LIMIT_MAX_CALLS:
        return False
    _hub_call_timestamps[client_ip].append(now)
    return True


def discover_wrappers():
    """Read all manifest.json files under wrappers/<app>/."""
    wrappers = []
    if not os.path.isdir(WRAPPERS_DIR):
        return wrappers

    for name in sorted(os.listdir(WRAPPERS_DIR)):
        manifest_path = os.path.join(WRAPPERS_DIR, name, "manifest.json")
        if os.path.isfile(manifest_path):
            try:
                with open(manifest_path, "r", encoding="utf-8") as f:
                    manifest = json.load(f)
                manifest["_dir"] = name
                wrappers.append(manifest)
            except (json.JSONDecodeError, OSError):
                continue
    return wrappers


@app.route("/")
def index():
    wrappers = discover_wrappers()
    return render_template("index.html", wrappers=wrappers)


@app.route("/install/<app_name>", methods=["POST"])
def install(app_name: str):
    """Install a new wrapper scaffold via the web hub."""
    # Validate app_name from URL path before any processing
    name_error = _validate_hub_app_name(app_name)
    if name_error is not None:
        return jsonify({"ok": False, "error": name_error}), 400

    auth = _require_api_key()
    if auth is not None:
        return auth
    client_ip = request.remote_addr or "unknown"
    if not _check_hub_rate_limit(client_ip):
        return (
            jsonify(
                {
                    "ok": False,
                    "error": "Rate limit exceeded. Try again later.",
                }
            ),
            429,
        )
    result = install_wrapper(app_name)
    if result["ok"]:
        return jsonify({"ok": True, "message": result["message"]})
    return jsonify({"ok": False, "error": result["error"]}), 400


if __name__ == "__main__":
    # WARNING: debug=True is for local development only. Never run the Hub
    # with debug=True when it is reachable by other users or the network —
    # Werkzeug's debugger can execute arbitrary code. Use hub/run_production.py
    # (waitress) for production deployment.
    app.run(debug=False, port=5000)