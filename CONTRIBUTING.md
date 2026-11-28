# Contributing to DeskBridge

Thank you for your interest in contributing to DeskBridge! This project aims
to create a universal, safe, and auditable interface for controlling desktop
applications through AI agents.

## Ways to contribute

1. **Add a new wrapper** for a desktop application (Blender, GIMP, LibreOffice, OBS, etc.)
2. **Add a new desktop backend** (MCP, Claude Desktop, pyautogui, etc.)
3. **Improve security** (sandboxing, allowlist, rate limiting)
4. **Improve documentation** (examples, troubleshooting, translations)
5. **Fix bugs** and improve test coverage

## Adding a new wrapper

DeskBridge uses a pluggable wrapper architecture. To add support for a new
desktop application, create a directory under `wrappers/<app_name>/` with
three files. No changes to `core/` are required.

### Required files

#### `wrappers/<app_name>/manifest.json`

Declares metadata and available actions:

```json
{
  "name": "myapp",
  "version": "0.1.0",
  "target_app": "myapp",
  "description": "Control MyApp via CLI",
  "actions": {
    "do_something": {
      "description": "Perform an action in MyApp",
      "risk": "medium",
      "args": {
        "input": {"type": "string", "description": "Input file path"},
        "output": {"type": "string", "description": "Output file path"}
      }
    }
  }
}
```

Each action requires:
- `description` (string): human-readable description
- `risk` (string): `"low"`, `"medium"`, or `"high"`
- `args` (object): parameter definitions with `type` and `description`

#### `wrappers/<app_name>/actions.py`

Implements the actual control logic. Each function must return
`{"ok": bool, "message": str}` or `{"ok": False, "error": str}`.

Example:

```python
import subprocess
import os
from core.security import validate_path_safe


def do_something(input_file: str, output_file: str) -> dict:
    try:
        validate_path_safe(input_file)
        validate_path_safe(output_file)
    except ValueError as exc:
        return {"ok": False, "error": str(exc)}

    if not os.path.exists(input_file):
        return {"ok": False, "error": f"Input file not found: {input_file}"}

    result = subprocess.run(
        ["myapp", "--input", input_file, "--output", output_file],
        capture_output=True,
        text=True,
        timeout=300,
    )
    if result.returncode == 0:
        return {"ok": True, "message": f"Processed {input_file} to {output_file}"}
    return {"ok": False, "error": result.stderr}
```

#### `wrappers/<app_name>/cli.py`

CLI entry point using argparse:

```python
import argparse
import sys

from .actions import do_something


def main(argv=None):
    parser = argparse.ArgumentParser(prog="deskbridge myapp")
    sub = parser.add_subparsers(dest="command")

    do_p = sub.add_parser("do_something", help="Do something in MyApp")
    do_p.add_argument("--input", required=True)
    do_p.add_argument("--output", required=True)
    do_p.add_argument("--confirm", action="store_true")

    args = parser.parse_args(argv)

    if args.command == "do_something":
        result = do_something(args.input, args.output)
        if result["ok"]:
            print(f"[OK] {result['message']}")
        else:
            print(f"[FAILED] {result['error']}")
            sys.exit(1)
    else:
        parser.print_help()
        sys.exit(1)
```

### Using the new wrapper

```bash
python deskbridge.py install myapp
python deskbridge.py myapp do_something --input in.txt --output out.txt --confirm
```

## Adding a new desktop backend

To add a new desktop control backend (e.g. MCP, Claude Desktop), subclass
`DesktopBackend` from `core.desktop_control` and register it:

```python
from core.desktop_control import DesktopBackend, register_backend

class MyBackend(DesktopBackend):
    name = "mybackend"

    def capture(self, app=None, mode="som"):
        ...
    def click(self, element=None, coordinate=None, app=None, ...):
        ...
    # implement all abstract methods

register_backend(MyBackend())
```

## Security guidelines

- All file paths are validated for path traversal before use.
- Commands are checked against a block list and allowlist.
- Desktop coordinates are validated against screen bounds.
- Rate limiting prevents abuse of risky actions.
- Sensitive values (passwords, tokens, file paths) are redacted in logs.

Never commit API keys, tokens, or credentials.

## Testing

Run the test suite:

```bash
python tests/test_discovery.py
```

All tests must pass before submitting a PR. Add tests for any new
functionality you contribute.

## Submitting changes

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/your-feature`)
3. Make your changes
4. Run tests to verify nothing is broken
5. Commit with a descriptive message
6. Push to your fork and open a Pull Request

## Code style

- All code, comments, docstrings, and string literals must be in **formal English**.
- No Indonesian or other languages in code.
- Use type hints where practical.
- Keep functions small and focused on a single responsibility.

## Questions

Open an issue on GitHub for questions or discussions.
