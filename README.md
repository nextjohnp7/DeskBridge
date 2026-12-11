# DeskBridge

Universal interface for controlling desktop applications through AI agents.

## Structure
- `core/` — service layer, confirmation, activity log, chart, desktop control, loader, installer, MCP server
- `wrappers/` — per-application wrappers (starting with Blender)
- `tests/` — wrapper and service tests
- `deskbridge.py` — CLI transport layer (thin)
- `mcp_server.py` — MCP transport entry point (thin)
- `hub/` — Flask web registry (HTTP transport)

## Architecture

DeskBridge separates concerns into three layers so each can be extended
independently. Community contributors should only need to touch the
**wrapper layer** — no changes to core are required to add a new app.

### 1. Service layer (`core/service.py`)

The single source of truth for all business logic:

| Responsibility | Functions |
|----------------|-----------|
| Wrapper execution | `execute_wrapper_action()`, `install_wrapper_app()`, `list_wrappers()` |
| Desktop control | `desktop_capture()`, `desktop_click()`, `desktop_type()`, `desktop_key()`, `desktop_scroll()`, `desktop_drag()`, `desktop_list_apps()`, `desktop_list_windows()`, `desktop_focus_app()`, `desktop_list_backends()` |
| Activity log | `activity_read_logs()`, `activity_clear_logs()`, `activity_get_stats()` |
| Chart generation | `chart_generate()` |

Every security check (allowlist, parameter validation, confirmation) happens
here **before** execution. Nothing is sent to a remote server.

### 2. CLI layer (`deskbridge.py`)

Thin transport layer. Only parses command-line arguments and calls
`core.service` functions. No business logic lives here.

```bash
python deskbridge.py blender render_scene --file_path scene.blend --output_path out.png --confirm
python deskbridge.py desktop click --coordinate 100 200 --confirm
python deskbridge.py log
python deskbridge.py chart
```

### 3. Transport layers

| Transport | Entry point | Protocol |
|-----------|-------------|----------|
| CLI | `deskbridge.py` | Command-line arguments |
| MCP | `mcp_server.py` (or `core/mcp_server.py`) | stdio (Model Context Protocol) |
| HTTP/Web | `hub/app.py` | REST (Flask) |

All transports call into `core.service`. Adding a new transport (e.g. a GUI,
a gRPC server, a WebSocket server) only requires writing a new thin layer
that calls `core.service` — no changes to existing code.

## Wrapper contract (for community contributors)

To add a new desktop application, create a directory under `wrappers/<app>/`
with three files. No changes to `core/` are required.

### `wrappers/<app>/manifest.json`

Declares the wrapper metadata and available actions:

```json
{
  "name": "libreoffice",
  "version": "0.1.0",
  "target_app": "libreoffice",
  "description": "Control LibreOffice via headless mode",
  "actions": {
    "convert": {
      "description": "Convert a document to PDF",
      "risk": "medium",
      "args": {
        "input": {"type": "string", "description": "Input file path"},
        "output": {"type": "string", "description": "Output file path"}
      }
    }
  }
}
```

Each action requires: `description` (string), `risk` (`low`/`medium`/`high`),
and `args`. `args` accepts two shapes:
- **object**: `{"input": {"type": "string", "description": "..."}}` — used by most CLI wrappers.
- **list**: `["file_path", "output_path"]` — used by GUI app wrappers (Blender, GIMP).
Both are valid; validation accepts either shape.

### `wrappers/<app>/actions.py`

Implements the actual application control logic. Each function returns
`{"ok": bool, "message": str}` or `{"ok": False, "error": str}`.

### `wrappers/<app>/cli.py`

CLI entry point using argparse. Exposed as `deskbridge <app> <action> [args]`.

Example:

```python
import argparse
import sys

def main(argv=None):
    parser = argparse.ArgumentParser(prog="deskbridge libreoffice")
    sub = parser.add_subparsers(dest="command")

    convert = sub.add_parser("convert", help="Convert document to PDF")
    convert.add_argument("--input", required=True)
    convert.add_argument("--output", required=True)
    convert.add_argument("--confirm", action="store_true")

    args = parser.parse_args(argv)
    if args.command == "convert":
        from .actions import convert_document
        result = convert_document(args.input, args.output)
        if result["ok"]:
            print(f"[OK] {result['message']}")
        else:
            print(f"[FAILED] {result['error']}")
            sys.exit(1)
    else:
        parser.print_help()
        sys.exit(1)
```

Install it with:

```bash
python deskbridge.py install libreoffice
```

Then use it:

```bash
python deskbridge.py libreoffice convert --input doc.docx --output doc.pdf --confirm
```

## Usage (MVP)
```bash
python deskbridge.py blender render_scene --file_path scene.blend --output_path out.png --confirm
```

Without `--confirm`, a confirmation prompt is displayed for risky actions.

## Install a new wrapper
```bash
python deskbridge.py install <app_name>
```

Creates a scaffold under `wrappers/<app_name>/` with `manifest.json`, `actions.py`, and `cli.py`.

## Run CLI-Hub (registry website)
Development:
```bash
python hub/app.py
```
Then open `http://127.0.0.1:5000/`.

Production (waitress WSGI server):
```bash
python hub/run_production.py
```

## Activity log
```bash
python deskbridge.py log [limit]
```
Displays recent activity log entries (newest first). Optional `limit` restricts the number of entries.

## Chart generation
```bash
python deskbridge.py chart
```
Generates an SVG bar chart of activity statistics (success vs. failure per wrapper) and saves it to `reports/activity_chart.svg`.

## Desktop control
```bash
python deskbridge.py desktop <action> [options]
```

Controls any desktop application through screenshots, mouse clicks, keyboard input, scrolling, and dragging via the Hermes `computer_use` tool. Available actions:

- `capture` — Take a screenshot (`--app`, `--mode som|vision|ax`)
- `click` — Click an element (`--element`, `--coordinate X Y`, `--app`, `--button`, `--delivery-mode background|foreground`, `--confirm`)
- `type` — Type text (`text`, `--app`, `--delivery-mode`, `--confirm`)
- `key` — Press key combo (`keys`, e.g. `ctrl+s`, `return`, `--app`, `--delivery-mode`, `--confirm`)
- `scroll` — Scroll (`direction up|down|left|right`, `--amount`, `--app`, `--delivery-mode`)
- `drag` — Drag between elements (`--from-element`, `--from-coordinate X Y`, `--to-element`, `--to-coordinate X Y`, `--app`, `--delivery-mode`, `--confirm`)
- `list-apps` — List running applications
- `list-windows` — List open windows
- `focus-app` — Focus an application (`app`, `--raise-window`)

Risky actions (`click`, `type`, `key`, `drag`) require confirmation (`y/n`) unless `--confirm` is passed. All desktop actions are recorded in the activity log.

**Note:** Desktop control works with any registered backend. By default, DeskBridge tries the Hermes `computer_use` backend (when running inside the Hermes agent) and falls back to the PyAutoGUI backend (if `pip install pyautogui` has been done). If no backend is available, commands return a clear error explaining how to install one.

## Pluggable desktop backends

`core.desktop_control` uses a pluggable backend architecture so DeskBridge is
not locked to a single desktop automation vendor:

- `DesktopBackend` — abstract base class; subclass it to add a new backend.
- `HermesComputerUseBackend` — wraps the Hermes `computer_use` tool (cua-driver).
- `PyAutoGUIBackend` — wraps PyAutoGUI for cross-platform desktop control without the Hermes agent.
- `DesktopController` — auto-detects available backends and routes calls to the first one.

To add a non-Hermes backend (MCP, Claude Desktop, pyautogui, etc.):

```python
from core.desktop_control import DesktopBackend, register_backend

class MCPDesktopBackend(DesktopBackend):
    name = "mcp"
    def capture(self, app=None, mode="som"): ...
    def click(self, element=None, coordinate=None, app=None, ...): ...
    # implement all abstract methods

register_backend(MCPDesktopBackend())
```

Register backends before calling any desktop function. The controller tries
backends in registration order and uses the first available one.

## MCP Server (Model Context Protocol)

DeskBridge includes an MCP server so AI agents like Claude Desktop, Cursor,
and other MCP-compatible agents can connect directly without custom code.

### Run the MCP server

```bash
python mcp_server.py
```

The server communicates over stdio and exposes 15 tools:

| Tool | Description |
|------|-------------|
| `desktop_capture` | Capture screenshot |
| `desktop_click` | Click element/coordinate |
| `desktop_type` | Type text |
| `desktop_key` | Press key combination |
| `desktop_scroll` | Scroll |
| `desktop_drag` | Drag between points |
| `desktop_list_apps` | List running applications |
| `desktop_list_windows` | List open windows |
| `desktop_focus_app` | Focus an application |
| `desktop_list_backends` | List desktop backends |
| `wrapper_call` | Call a wrapper action |
| `wrapper_install` | Install a new wrapper |
| `wrapper_list` | List installed wrappers |
| `activity_log_read` | Read activity log |
| `activity_chart_generate` | Generate activity chart |

### Configure in Hermes Agent

Add to `~/.hermes/config.yaml`:

```yaml
mcp_servers:
  deskbridge:
    command: "python"
    args: ["path/to/DeskBridge/mcp_server.py"]
```

Replace `path/to/DeskBridge/mcp_server.py` with the actual path to your DeskBridge installation. Restart Hermes Agent. The MCP tools become available as `mcp_deskbridge_*` in every conversation.

### Configure in Claude Desktop

Add to `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "deskbridge": {
      "command": "python",
      "args": ["path/to/DeskBridge/mcp_server.py"]
    }
  }
}
```

Replace `path/to/DeskBridge/mcp_server.py` with the actual path to your DeskBridge installation.

## Security Model

DeskBridge is designed to be safe, auditable, and transparent. Every action
passes through centralized security checks before execution.

### Safety confirmations

| Risk level | Behavior |
|------------|----------|
| **low** | Auto-approved, no prompt |
| **medium** | Requires explicit y/n confirmation (or `--confirm` flag) |
| **high** | Requires explicit y/n confirmation (or `--confirm` flag) |

**How confirmation works:**
1. User runs a medium/high-risk action (e.g. `click`, `type`, `key`, `drag`).
2. DeskBridge prints the action description and asks `Proceed? (y/n):`.
3. Only `y` approves; anything else cancels.
4. The `--confirm` flag skips the prompt (for automation/CI).
5. In non-interactive sessions (no TTY, e.g. CI/CD, MCP server), medium/high-risk actions are **rejected** unless `--confirm` is passed.
6. Every decision (approved/rejected/cancelled) is recorded to `logs/activity.log`.

### Allowlist (command restriction)

Only apps with an installed wrapper under `wrappers/<app>/manifest.json` can be executed.
Only actions declared in that manifest's `actions` field are permitted.
Unknown apps and unknown actions are **rejected before execution** with a clear error.

### Parameter validation

All parameters are validated for type and range before being passed to a wrapper:
- Integer parameters must be integers (string coercion attempted).
- Numeric parameters can have `min`/`max` bounds.
- Coordinate parameters must be `[x, y]` pairs within valid bounds.
- Invalid parameters raise a clear error and block execution.

### Blocked applications

Applications on the security block list (`BLOCKED_APPS` in `core.confirm`) are
rejected even if a wrapper is installed. Add dangerous system processes here.

### Activity logging

Every action and confirmation decision is recorded to `logs/activity.log` as
one JSON record per line (JSON Lines / NDJSON):

```json
{"timestamp": "2026-11-26T10:30:00.123456", "version": 1, "app": "blender", "action": "render", "args": {"file": "[REDACTED]", "output": "[REDACTED]"}, "status": "success", "message": "Render completed"}
```

| Field | Description |
|-------|-------------|
| `timestamp` | ISO 8601 timestamp when the action occurred |
| `version` | Log record schema version (currently `1`) |
| `app` | Wrapper/application name |
| `action` | Action performed |
| `args` | Input arguments (sensitive values redacted) |
| `status` | `success`, `failed`, `rejected`, or `cancelled` |
| `message` | Detail message (sensitive content redacted) |

**Sensitive data sanitization:** File paths, text content, passwords, tokens,
and other potentially sensitive values are automatically replaced with
`"[REDACTED]"` before being written. The key is preserved for audit purposes.

**Log rotation:** When `logs/activity.log` exceeds 10 MB, it is rotated to
`activity.log.1`, `activity.log.2`, etc., up to 5 rotations. Oldest rotations
are deleted automatically.

**Retention:** Log records older than 30 days are automatically removed on each
write. Set `RETENTION_DAYS = 0` in `core.activity_log.py` to disable.

**No API keys, tokens, passwords, or credentials are stored in code or logs.**

### Hub install endpoint authentication

The CLI-Hub `POST /install/<app_name>` endpoint can be protected with an API
key. Set the environment variable `DESKBRIDGE_HUB_API_KEY` before starting the
Hub (`hub/app.py`). When set, every install request must include the header
`X-API-Key: <value>`; comparison uses `secrets.compare_digest` (timing-safe).
When unset (development mode), no authentication is required.

```bash
# Linux / macOS
export DESKBRIDGE_HUB_API_KEY="your-secret-key"
python hub/app.py

# Windows (PowerShell)
$env:DESKBRIDGE_HUB_API_KEY="your-secret-key"
python hub/app.py
```

Calling `POST /install/<app_name>` without a valid `X-API-Key` returns HTTP 401
when the env var is configured.


Read logs:
```bash
python deskbridge.py log [limit]
```

Get log statistics:
```python
from core.activity_log import get_log_stats
stats = get_log_stats()
# Returns total_entries, status_counts, app_counts, action_counts,
# oldest_timestamp, newest_timestamp, log_file_exists, log_file_size_bytes
```

Clear all logs (including rotated files):
```bash
# Programmatically:
from core.activity_log import clear_logs
clear_logs()
```


### Local validation before execution

All security checks (allowlist, parameter validation, confirmation) happen
**locally before** any desktop action or wrapper code is executed. Nothing is
sent to a remote server.

## Quick Start Guide

### Step 1: Install dependencies

```bash
pip install -r requirements.txt
```

Core wrappers use Python standard library only. `Flask` and `waitress` are
only needed for the CLI-Hub web registry. `mcp` is needed for the MCP server.
`pyautogui` is optional — only needed if you want desktop control outside the
Hermes agent.

### Step 2: Verify the installation

```bash
python deskbridge.py wrappers
```

Expected output (26 terpasang):

```text
  - blender v0.1.0 (blender)
  - clamav v0.1.0 (clamscan)
  - docker v0.1.0 (docker)
  - exiftool v0.1.0 (exiftool)
  - fd v0.1.0 (fd)
  - ffmpeg v0.1.0 (ffmpeg)
  - gimp v0.1.0 (gimp)
  - git v0.1.0 (git)
  - gnupg v0.1.0 (gpg)
  - graphviz v0.1.0 (dot)
  - handbrake v0.1.0 (handbrake)
  - imagemagick v0.1.0 (imagemagick)
  - inkscape v0.1.0 (inkscape)
  - jq v0.1.0 (jq)
  - libreoffice v0.1.0 (libreoffice)
  - musescore v0.1.0 (musescore)
  - obsidian v0.1.0 (Obsidian)
  - pandoc v0.1.0 (pandoc)
  - ripgrep v0.1.0 (rg)
  - sox v0.1.0 (sox)
  - template v0.1.0 (template)
  - terraform v0.1.0 (terraform)
  - vlc v0.1.0 (vlc)
  - yq v0.1.0 (yq)
  - yt-dlp v0.1.0 (yt-dlp)
  - zotero v0.1.0 (Zotero)
```

### Step 3: Try a low-risk action (no confirmation needed)

```bash
python deskbridge.py desktop list-apps
```

Expected output (if a desktop backend is available):

```text
Active window: Code
  - Code
```

If no backend is available:

```text
No desktop backend is available
Install Hermes Agent (for the computer_use backend) or install pyautogui
(for the PyAutoGUI backend), or register a custom DesktopBackend subclass.
```

### Step 4: Try a wrapper action (Blender render)

Blender wrapper declares a `render_scene` action (medium risk). It requires
`--file_path` and `--output_path` arguments.

```bash
python deskbridge.py blender render_scene --file_path scene.blend --output_path out.png --confirm
```

Expected output (if Blender binary is not installed — expected on most
systems):

```text
Wrapper: Blender v0.1.0 (blender)
[FAILED] Blender binary not found. Install Blender and add it to PATH.
```

If Blender **is** installed and the render succeeds:

```text
Wrapper: Blender v0.1.0 (blender)
[OK] Wrapper 'blender' action 'render_scene' completed
[LOG] Action recorded: blender render_scene
```

### Step 5: Try GIMP export

```bash
python deskbridge.py gimp export --input photo.xcf --output photo.png --confirm
```

Expected output (if GIMP binary is not installed):

```text
Wrapper: GIMP v0.1.0 (gimp)
[FAILED] GIMP binary not found. Install GIMP and add it to PATH.
```

### Step 6: View activity log

```bash
python deskbridge.py log
```

Expected output:

```text
[FAILED] 2026-11-26T10:30:00.123456 blender render_scene Blender binary not found. Install Blender and add it to PATH.
[FAILED] 2026-11-26T10:31:00.456789 gimp export GIMP binary not found. Install GIMP and add it to PATH.
```

### Step 7: Generate activity chart

```bash
python deskbridge.py chart
```

Expected output:

```text
[OK] Chart generated: reports/activity_chart.svg
```

Open `reports/activity_chart.svg` in any browser to view the SVG bar chart.

## End-to-End Examples

### Example 1: Blender 3D render (medium risk)

**Prerequisites:** Blender installed and in PATH.

```bash
# Step 1: Install Blender wrapper (if not already installed)
python deskbridge.py install blender

# Step 2: Edit wrappers/blender/actions.py to implement real render logic
# (see wrappers/blender/actions.py for the current stub implementation)

# Step 3: Run render with confirmation
python deskbridge.py blender render_scene --file_path project.blend --output_path render.png --confirm
```

**Expected output (success):**

```text
Wrapper: Blender v0.1.0 (blender)
[OK] Rendered project.blend to render.png
[LOG] Action recorded: blender render_scene
```

**Expected output (user cancels):**

```text
Wrapper: Blender v0.1.0 (blender)
[DESKBRIDGE] Confirm action [medium]
Action: render on blender
Target app: blender
Proceed? (y/n): n
Cancelled by user.
```

### Example 2: GIMP image export (medium risk)

**Prerequisites:** GIMP installed and in PATH.

```bash
python deskbridge.py gimp export --input design.xcf --output design.png --confirm
```

**Expected output (success):**

```text
Wrapper: GIMP v0.1.0 (gimp)
[OK] Exported design.xcf to design.png
[LOG] Action recorded: gimp export
```

### Example 3: Desktop control with PyAutoGUI (no Hermes needed)

**Prerequisites:** `pip install pyautogui`

```bash
# Capture screenshot
python deskbridge.py desktop capture --confirm

# Click at coordinate (requires confirmation)
python deskbridge.py desktop click --coordinate 500 300 --confirm

# Type text (requires confirmation)
python deskbridge.py desktop type "Hello, DeskBridge!" --confirm

# Press hotkey (requires confirmation)
python deskbridge.py desktop key ctrl+s --confirm

# List active apps (low risk, no confirmation)
python deskbridge.py desktop list-apps
```

**Expected output (capture):**

```text
Captured screenshot: /tmp/xxx.png
Screenshot saved: /tmp/xxx.png
```

## Troubleshooting

| Problem | Possible cause | Solution |
|---------|---------------|----------|
| `No desktop backend is available` | No Hermes agent and no PyAutoGUI | Install `pyautogui` or run inside Hermes Agent |
| `Application 'X' is not installed or not allowed` | Wrapper not installed | Run `python deskbridge.py install X` |
| `Action 'X' is not declared for application 'Y'` | Action not in manifest | Check `wrappers/Y/manifest.json` for available actions |
| `X binary not found` | Desktop app not installed | Install the desktop application and add it to PATH |
| `Cannot confirm in non-interactive session` | Running in CI/MCP without `--confirm` | Add `--confirm` flag or run in interactive terminal |
| `EOFError when reading input` | stdin not a TTY | Use `--confirm` flag or run interactively |
| `ModuleNotFoundError: No module named 'mcp'` | MCP package not installed | `pip install mcp` |
| `ModuleNotFoundError: No module named 'flask'` | Flask not installed | `pip install -r requirements.txt` |
| `ModuleNotFoundError: No module named 'waitress'` | waitress not installed | `pip install -r requirements.txt` |
| MCP server won't start | `mcp` package missing | `pip install mcp` |
| `Permission denied` on log file | File permissions | Check `logs/` directory permissions |
| Chart SVG is empty | No activity recorded yet | Run some actions first, then `python deskbridge.py chart` |

### Debug tips

**Check which backends are available:**

```bash
python -c "from core.desktop_control import DesktopController; c = DesktopController(); print(c.list_backends())"
```

**Check activity log stats:**

```bash
python -c "from core.activity_log import get_log_stats; import json; print(json.dumps(get_log_stats(), indent=2))"
```

**Validate all wrappers load correctly:**

```bash
python -c "
from core.service import list_wrappers
result = list_wrappers()
for w in result['wrappers']:
    print(f\"{w['name']} v{w['version']}: {len(w.get('actions', {}))} actions\")
"
```

## FAQ

**Q: Do I need Hermes Agent to run DeskBridge?**
A: No. The CLI, wrapper execution, activity log, chart generation, and CLI-Hub
all work without Hermes Agent. Only desktop control requires either Hermes
Agent (computer_use backend) or PyAutoGUI.

**Q: Can I use DeskBridge with Claude Desktop?**
A: Yes. Configure the MCP server (see "Configure in Claude Desktop" above) and
Claude Desktop can call all 15 DeskBridge tools.

**Q: Are my file paths logged?**
A: File paths and other potentially sensitive values are automatically replaced
with `"[REDACTED]"` in the activity log. The key name is preserved for audit.

**Q: Can I add my own desktop backend?**
A: Yes. Subclass `DesktopBackend` from `core.desktop_control` and register it
with `register_backend()`. See "Pluggable desktop backends" above.

**Q: How do I contribute a new wrapper?**
A: Create `wrappers/<app>/` with `manifest.json`, `actions.py`, and `cli.py`.
No changes to `core/` are required. See "Wrapper contract" above.

## Distribution

### Supported platforms

| Platform | Status | Notes |
|----------|--------|-------|
| Windows 10/11 | Supported | Primary development platform |
| Linux (Ubuntu 22.04+) | Supported | Tested in CI |
| macOS 12+ | Supported | Not actively tested |

### Minimum versions

| Component | Minimum version | Notes |
|-----------|----------------|-------|
| Python | 3.11 | Required for type hints and `str \| None` syntax |
| Flask | 3.0.0 | Only for CLI-Hub web registry |
| waitress | 3.0.0 | Only for production CLI-Hub |
| mcp | 1.0.0 | Only for MCP server |
| pyautogui | Latest | Optional — for desktop control without Hermes |
| Blender | 3.0+ | Optional — for Blender wrapper |
| GIMP | 2.10+ | Optional — for GIMP wrapper |
| Inkscape | 1.0+ | Optional — for Inkscape wrapper |

### Installation

#### From source

```bash
git clone https://github.com/nextjohnp7/DeskBridge.git
cd DeskBridge
pip install -r requirements.txt
python deskbridge.py wrappers
```

#### With Docker

```bash
docker build -t deskbridge .
docker run --rm deskbridge python deskbridge.py wrappers
```

#### Run CLI-Hub

Development:
```bash
python hub/app.py
# Open http://127.0.0.1:5000/
```

Production (waitress):
```bash
python hub/run_production.py
```

#### Run MCP server

```bash
pip install mcp
python mcp_server.py
```

### Dependencies

Core wrappers use Python standard library only. Additional dependencies:

| Package | Purpose | Required for |
|---------|---------|--------------|
| Flask | Web framework | CLI-Hub |
| waitress | Production WSGI server | CLI-Hub production |
| mcp | Model Context Protocol | MCP server |
| pyautogui | Desktop automation | Desktop control (without Hermes) |

Install optional dependencies:

```bash
pip install flask waitress mcp pyautogui
```

### Desktop applications

Desktop application binaries (Blender, GIMP, Inkscape, etc.) are **not**
bundled and must be installed separately. Add them to your system PATH so
DeskBridge can invoke them.

```bash
# Example: verify Blender is available
blender --version
```

## Changelog

### v0.2.0 (unreleased)
- Service layer architecture (CLI, MCP, HTTP transports)
- PyAutoGUI backend for desktop control without Hermes
- MCP server with 15 tools for Claude Desktop, Cursor, etc.
- Security: path traversal protection, command allowlist, rate limiting
- Activity log sanitization, rotation, and retention
- 52 tests covering security, service, and transport layers

### v0.1.0
- Initial release with Blender, GIMP, Inkscape wrappers
- CLI-Hub web registry with install buttons
- Activity log and chart generation
- Desktop control via Hermes computer_use

- [x] Blender render wrapper
- [x] Core loader + confirmation
- [x] Activity log tracking
- [x] Chart generation (SVG)
- [x] Desktop control (computer_use + PyAutoGUI backends)
- [x] MCP server (15 tools for Claude Desktop, Cursor, etc.)
- [x] Simple CLI-Hub registry
- [x] Second application wrapper (GIMP)
- [x] Install command (`deskbridge install <app>`)
- [x] Web install via CLI-Hub (`POST /install/<app>`)
- [x] Production CLI-Hub (waitress)
- [x] Quick Start Guide
- [x] End-to-end examples (Blender, GIMP, PyAutoGUI)
- [x] Troubleshooting table
- [x] FAQ
- [x] Security: path traversal, command allowlist, rate limiting
- [x] Testing: 52 tests covering all layers
- [x] Distribution: Dockerfile, platform support, minimum versions
- [x] Contribution: CONTRIBUTING.md, wrapper template
- [x] Batch 1 CLI wrappers: FFmpeg, ImageMagick, Pandoc, LibreOffice, jq, ripgrep, fd, yq, ExifTool, Graphviz
- [x] Batch 2 CLI wrappers: HandBrakeCLI, yt-dlp, SoX, MuseScore, VLC CLI
- [x] Batch 3 CLI wrappers: Docker, Git, Terraform, GnuPG, ClamAV