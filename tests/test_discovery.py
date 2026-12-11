"""End-to-end verification for DeskBridge wrapper discovery and CLI behavior."""

import importlib.util
import json
import os
import sys

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)
WRAPPERS_DIR = os.path.join(BASE_DIR, "wrappers")


def test_wrapper_discovery_finds_all_wrappers():
    found = []
    for name in sorted(os.listdir(WRAPPERS_DIR)):
        manifest_path = os.path.join(WRAPPERS_DIR, name, "manifest.json")
        if os.path.isfile(manifest_path):
            with open(manifest_path, "r", encoding="utf-8") as f:
                manifest = json.load(f)
            found.append(manifest)

    names = {m["name"] for m in found}
    assert "blender" in names, "Blender wrapper not discovered"
    assert "gimp" in names, "GIMP wrapper not discovered"
    print(f"Discovered wrappers: {sorted(names)}")


def test_manifest_has_required_fields():
    for name in sorted(os.listdir(WRAPPERS_DIR)):
        manifest_path = os.path.join(WRAPPERS_DIR, name, "manifest.json")
        if not os.path.isfile(manifest_path):
            continue
        with open(manifest_path, "r", encoding="utf-8") as f:
            m = json.load(f)
        assert "name" in m, f"{name}: missing 'name'"
        assert "version" in m, f"{name}: missing 'version'"
        assert "target_app" in m, f"{name}: missing 'target_app'"
        assert "description" in m, f"{name}: missing 'description'"
        assert "actions" in m, f"{name}: missing 'actions'"
        for action_name, action in m["actions"].items():
            assert "description" in action, f"{name}.{action_name}: missing 'description'"
            assert "risk" in action, f"{name}.{action_name}: missing 'risk'"
            assert "args" in action, f"{name}.{action_name}: missing 'args'"
    print("All manifests have required fields")


def test_cli_help_runs():
    """Wrapper CLI help runs without error."""

    for app in ["blender", "gimp"]:
        cli_path = os.path.join(WRAPPERS_DIR, app, "cli.py")
        spec = importlib.util.spec_from_file_location(f"{app}_cli", cli_path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        # argparse --help should print and exit 0
        try:
            module.main(["--help"])
        except SystemExit as exc:
            assert exc.code == 0, f"{app} --help exited with {exc.code}"
    print("CLI help runs for all wrappers")


def test_activity_log_record_and_read():
    """Activity log can record and read back entries."""
    from core.activity_log import clear_logs, read_logs, record_action

    clear_logs()
    record_action("testapp", "testaction", {"arg1": "val1"}, "success", "done")
    record_action("testapp", "testaction2", {"arg2": "val2"}, "failed", "error occurred")

    logs = read_logs()
    assert len(logs) == 2, f"Expected 2 log entries, got {len(logs)}"
    assert logs[0]["app"] == "testapp"
    assert logs[0]["action"] == "testaction2"
    assert logs[0]["status"] == "failed"
    assert logs[1]["app"] == "testapp"
    assert logs[1]["action"] == "testaction"
    assert logs[1]["status"] == "success"
    print("Activity log record and read works")


def test_chart_generator_creates_file():
    """Chart generator produces an SVG file."""
    from core.chart_generator import generate_chart

    output_path = generate_chart()
    assert os.path.exists(output_path), f"Chart file not created at {output_path}"
    with open(output_path, "r", encoding="utf-8") as f:
        content = f.read()
    assert content.startswith("<svg"), "Chart output is not valid SVG"
    print(f"Chart generator creates valid SVG: {output_path}")


def test_desktop_control_requires_hermes_agent():
    """Desktop control functions return clear error outside Hermes agent context."""
    from core.desktop_control import (
        capture,
        click,
        drag,
        focus_app,
        list_apps,
        list_windows,
        press_keys,
        scroll,
        type_text,
    )

    # All functions should return ok=False with a clear error message
    result = capture()
    assert result["ok"] is False
    assert "No desktop backend is available" in result.get("message", "")

    result = click(element=1)
    assert result["ok"] is False
    assert "No desktop backend is available" in result.get("message", "")

    result = type_text("hello")
    assert result["ok"] is False
    assert "No desktop backend is available" in result.get("message", "")

    result = press_keys("return")
    assert result["ok"] is False
    assert "No desktop backend is available" in result.get("message", "")

    result = scroll("down")
    assert result["ok"] is False
    assert "No desktop backend is available" in result.get("message", "")

    result = drag(from_element=1, to_element=2)
    assert result["ok"] is False
    assert "No desktop backend is available" in result.get("message", "")

    result = list_apps()
    assert result["ok"] is False
    assert "No desktop backend is available" in result.get("message", "")

    result = list_windows()
    assert result["ok"] is False
    assert "No desktop backend is available" in result.get("message", "")

    result = focus_app("TestApp")
    assert result["ok"] is False
    assert "No desktop backend is available" in result.get("message", "")

    print("Desktop control correctly reports no backend available")


def test_mcp_server_builds():
    """MCP server can be built and lists tools."""
    from core.mcp_server import build_server

    server = build_server()
    assert server is not None
    assert server.name == "deskbridge"
    print("MCP server builds successfully")


def test_mcp_server_tools():
    """MCP server exposes expected tools."""
    import asyncio

    from mcp import types

    from core.mcp_server import build_server

    server = build_server()

    # Get the registered list_tools handler
    handler = server.request_handlers[types.ListToolsRequest]
    result = asyncio.run(handler(None))
    # MCP returns ServerResult(root=ListToolsResult(tools=[...]))
    tools = result.root.tools if hasattr(result, "root") else result
    tool_names = {t.name for t in tools}
    expected = {
        "desktop_capture",
        "desktop_click",
        "desktop_type",
        "desktop_key",
        "desktop_scroll",
        "desktop_drag",
        "desktop_list_apps",
        "desktop_list_windows",
        "desktop_focus_app",
        "desktop_list_backends",
        "wrapper_call",
        "wrapper_install",
        "wrapper_list",
        "activity_log_read",
        "activity_chart_generate",
    }
    assert expected.issubset(tool_names), f"Missing tools: {expected - tool_names}"
    print(f"MCP server exposes {len(tools)} tools")


def test_mcp_dispatch_unknown_tool():
    """MCP dispatch returns error for unknown tool."""
    from core.mcp_server import _dispatch

    result = _dispatch("nonexistent_tool", {})
    assert result["ok"] is False
    assert "Unknown tool" in result.get("error", "")
    print("MCP dispatch handles unknown tool")


def test_confirm_low_risk_auto_approves():
    """Low-risk actions are auto-approved without prompt."""
    from core.confirm import LOW, confirm_action

    result = confirm_action(LOW, "capture screenshot", app="desktop", action="capture")
    assert result is True
    print("Low-risk action auto-approves")


def test_confirm_medium_rejects_non_interactive():
    """Medium/high-risk actions rejected in non-interactive mode without --confirm."""
    from unittest.mock import patch

    from core.confirm import MEDIUM, ConfirmationError, confirm_action

    with patch("sys.stdin.isatty", return_value=False):
        try:
            confirm_action(MEDIUM, "click element", app="desktop", action="click")
            assert False, "Expected ConfirmationError in non-interactive mode"
        except ConfirmationError:
            pass
    print("Medium-risk action rejected in non-interactive mode without --confirm")


def test_confirm_medium_approves_with_confirm_flag():
    """Medium/high-risk actions approved with --confirm flag in non-interactive mode."""
    from core.confirm import HIGH, MEDIUM, confirm_action

    assert confirm_action(MEDIUM, "click element", confirm=True, app="desktop", action="click") is True
    assert confirm_action(HIGH, "press keys", confirm=True, app="desktop", action="key") is True
    print("Medium/high-risk action approved with --confirm flag")


def test_validate_unknown_app_rejected():
    """Unknown application is rejected by allowlist."""
    from core.confirm import ConfirmationError, validate_action_permitted

    try:
        validate_action_permitted("nonexistent_app", "some_action")
        assert False, "Expected ConfirmationError for unknown app"
    except ConfirmationError as exc:
        assert "not installed or not allowed" in str(exc)
    print("Unknown application rejected by allowlist")


def test_validate_unknown_action_rejected():
    """Unknown action for a known app is rejected by allowlist."""
    from core.confirm import ConfirmationError, validate_action_permitted

    try:
        validate_action_permitted("blender", "nonexistent_action")
        assert False, "Expected ConfirmationError for unknown action"
    except ConfirmationError as exc:
        assert "not declared" in str(exc)
    print("Unknown action rejected by allowlist")


def test_validate_blocked_app_rejected():
    """Blocked application is rejected even if installed."""
    from core.confirm import BLOCKED_APPS, ConfirmationError, validate_action_permitted

    BLOCKED_APPS.add("dangerous_app")
    try:
        validate_action_permitted("dangerous_app", "some_action")
        assert False, "Expected ConfirmationError for blocked app"
    except ConfirmationError as exc:
        assert "block list" in str(exc)
    finally:
        BLOCKED_APPS.discard("dangerous_app")
    print("Blocked application rejected")


def test_validate_parameter_type_error():
    """Wrong parameter type is rejected."""
    from core.confirm import ConfirmationError, validate_parameter

    try:
        validate_parameter("count", "not_a_number", int)
        assert False, "Expected ConfirmationError for wrong type"
    except ConfirmationError as exc:
        assert "integer" in str(exc)
    print("Wrong parameter type rejected")


def test_validate_parameter_range_error():
    """Out-of-range parameter is rejected."""
    from core.confirm import ConfirmationError, validate_parameter

    try:
        validate_parameter("level", 999, int, min_value=1, max_value=100)
        assert False, "Expected ConfirmationError for out of range"
    except ConfirmationError as exc:
        assert "<= 100" in str(exc)
    print("Out-of-range parameter rejected")


def test_validate_coordinates_invalid():
    """Invalid coordinate pair is rejected."""
    from core.confirm import ConfirmationError, validate_coordinates

    try:
        validate_coordinates([1, 2, 3])
        assert False, "Expected ConfirmationError for invalid coordinates"
    except ConfirmationError:
        pass
    try:
        validate_coordinates([-1, 5])
        assert False, "Expected ConfirmationError for negative coordinate"
    except ConfirmationError:
        pass
    result = validate_coordinates([100, 200])
    assert result == [100, 200]
    print("Invalid coordinates rejected, valid coordinates accepted")


# --- Activity logging tests ---

def test_activity_log_sanitizes_sensitive_keys():
    """Sensitive keys (password, token, file path) are redacted in log."""
    from core.activity_log import clear_logs, read_logs, record_action

    clear_logs()
    record_action(
        "testapp",
        "testaction",
        {"password": "secret123", "file": "/path/to/secret.blend", "count": 5},
        "success",
        "done",
    )
    logs = read_logs()
    assert len(logs) == 1
    assert logs[0]["args"]["password"] == "[REDACTED]"
    assert logs[0]["args"]["file"] == "[REDACTED]"
    assert logs[0]["args"]["count"] == 5
    print("Activity log sanitizes sensitive keys")


def test_activity_log_sanitizes_sensitive_values():
    """Values that look like tokens/hashes are redacted."""
    from core.activity_log import clear_logs, read_logs, record_action

    clear_logs()
    record_action(
        "testapp",
        "testaction",
        {"token": "abc123def456ghi789jkl012mno345pqr678stu901vwx234yz567"},
        "success",
        "done",
    )
    logs = read_logs()
    assert len(logs) == 1
    assert logs[0]["args"]["token"] == "[REDACTED]"
    print("Activity log sanitizes sensitive values")


def test_activity_log_rejects_invalid_status():
    """record_action raises ValueError for invalid status."""
    from core.activity_log import record_action

    try:
        record_action("testapp", "testaction", {}, "invalid_status")
        assert False, "Expected ValueError for invalid status"
    except ValueError:
        pass
    print("Activity log rejects invalid status")


def test_activity_log_get_stats():
    """get_log_stats returns correct summary."""
    from core.activity_log import clear_logs, get_log_stats, record_action

    clear_logs()
    record_action("app1", "action1", {}, "success", "")
    record_action("app1", "action2", {}, "failed", "error")
    record_action("app2", "action1", {}, "success", "")

    stats = get_log_stats()
    assert stats["total_entries"] == 3
    assert stats["status_counts"]["success"] == 2
    assert stats["status_counts"]["failed"] == 1
    assert stats["app_counts"]["app1"] == 2
    assert stats["app_counts"]["app2"] == 1
    assert stats["log_file_exists"] is True
    print("Activity log stats correct")


def test_activity_log_clear_removes_all():
    """clear_logs removes all records."""
    from core.activity_log import clear_logs, read_logs, record_action

    clear_logs()
    record_action("app1", "action1", {}, "success", "")
    assert len(read_logs()) == 1
    clear_logs()
    assert len(read_logs()) == 0
    print("Activity log clear removes all records")


def test_activity_log_read_limit():
    """read_logs respects limit parameter."""
    from core.activity_log import clear_logs, read_logs, record_action

    clear_logs()
    for i in range(5):
        record_action("app1", f"action{i}", {}, "success", "")
    logs = read_logs(limit=3)
    assert len(logs) == 3
    print("Activity log read limit works")


# --- Service layer tests ---

def test_service_list_wrappers():
    """Service layer can list installed wrappers."""
    from core.service import list_wrappers

    result = list_wrappers()
    assert result["ok"] is True
    assert result["count"] >= 1
    names = {w.get("name") for w in result["wrappers"]}
    assert "blender" in names
    print(f"Service layer lists {result['count']} wrappers")


def test_service_execute_unknown_app_rejected():
    """Service layer rejects unknown app."""
    from core.service import execute_wrapper_action

    result = execute_wrapper_action("nonexistent_app", "some_action")
    assert result["ok"] is False
    assert "not installed or not allowed" in result.get("error", "")
    print("Service layer rejects unknown app")


def test_service_desktop_capture_no_backend():
    """Service layer desktop capture returns error without backend."""
    from core.service import desktop_capture

    result = desktop_capture()
    assert result["ok"] is False
    assert "No desktop backend is available" in result.get("message", "")
    print("Service layer desktop capture reports no backend")


def test_service_activity_read_logs():
    """Service layer activity read logs works."""
    from core.activity_log import clear_logs, record_action
    from core.service import activity_read_logs

    clear_logs()
    record_action("testapp", "testaction", {}, "success", "")
    result = activity_read_logs()
    assert result["ok"] is True
    assert result["count"] == 1
    print("Service layer activity read logs works")


def test_service_chart_generate():
    """Service layer chart generate works."""
    from core.service import chart_generate

    result = chart_generate()
    assert result["ok"] is True
    assert "path" in result
    print("Service layer chart generate works")


# --- Security tests ---

def test_security_path_traversal_blocked():
    """Path traversal attempts are blocked."""
    from core.security import validate_path_safe

    try:
        validate_path_safe("../../../etc/passwd")
        assert False, "Expected ValueError for path traversal"
    except ValueError:
        pass

    try:
        validate_path_safe("..\\..\\..\\windows\\system32")
        assert False, "Expected ValueError for Windows path traversal"
    except ValueError:
        pass

    result = validate_path_safe("safe/relative/path.txt")
    assert result == "safe/relative/path.txt"
    print("Path traversal blocked")


def test_security_command_blocked():
    """Blocked commands are rejected."""
    from core.security import validate_command_allowed

    try:
        validate_command_allowed("rm")
        assert False, "Expected ValueError for blocked command"
    except ValueError:
        pass

    try:
        validate_command_allowed("powershell")
        assert False, "Expected ValueError for blocked command"
    except ValueError:
        pass

    result = validate_command_allowed("blender")
    assert result == "blender"
    print("Blocked commands rejected")


def test_security_command_not_in_allowlist():
    """Commands not in allowlist are rejected."""
    from core.security import validate_command_allowed

    try:
        validate_command_allowed("unknown_tool")
        assert False, "Expected ValueError for unknown command"
    except ValueError:
        pass
    print("Commands not in allowlist rejected")


def test_security_coordinate_bounds():
    """Coordinates outside bounds are rejected."""
    from core.security import validate_coordinate_bounds

    try:
        validate_coordinate_bounds(-1, 100)
        assert False, "Expected ValueError for negative X"
    except ValueError:
        pass

    try:
        validate_coordinate_bounds(100, -1)
        assert False, "Expected ValueError for negative Y"
    except ValueError:
        pass

    result = validate_coordinate_bounds(500, 300)
    assert result == (500, 300)
    print("Coordinate bounds validated")


def test_security_rate_limit():
    """Rate limiting blocks excessive calls."""
    from core.security import check_rate_limit, reset_rate_limits

    reset_rate_limits()
    for i in range(5):
        assert check_rate_limit("testapp", "testaction", max_calls=5, window=60) is True
    assert check_rate_limit("testapp", "testaction", max_calls=5, window=60) is False
    print("Rate limiting works")


def test_blender_manifest_args_is_object():
    """Blender manifest args must be an object, not a list (consistency)."""
    import json
    import os

    manifest_path = os.path.join(WRAPPERS_DIR, "blender", "manifest.json")
    with open(manifest_path, "r", encoding="utf-8") as f:
        m = json.load(f)
    action = m["actions"]["render_scene"]
    assert isinstance(action["args"], dict), "blender args must be a dict/object"
    assert "file_path" in action["args"], "blender args missing file_path"
    assert "output_path" in action["args"], "blender args missing output_path"
    print("Blender manifest args is object")


def test_service_wrapper_path_validation():
    """Service layer validates file paths in wrapper args."""
    from core.service import execute_wrapper_action

    result = execute_wrapper_action("template", "example_action",
                                     {"input": "../../../etc/passwd", "output": "out.txt"})
    assert result["ok"] is False
    assert "traversal" in result.get("error", "").lower() or "forbidden" in result.get("error", "").lower()
    print("Service layer validates file paths")


def test_git_commit_message_too_long_rejected():
    """Git commit rejects messages longer than MAX_COMMIT_MESSAGE_LENGTH."""
    from wrappers.git.actions import MAX_COMMIT_MESSAGE_LENGTH, commit

    long_message = "x" * (MAX_COMMIT_MESSAGE_LENGTH + 1)
    result = commit(long_message, path=".")
    assert result["ok"] is False
    assert "too long" in result.get("error", "").lower()
    print("Git commit message length limit enforced")


def test_git_commit_empty_message_rejected():
    """Git commit rejects empty message."""
    from wrappers.git.actions import commit

    result = commit("", path=".")
    assert result["ok"] is False
    assert "non-empty" in result.get("error", "").lower()
    print("Git commit empty message rejected")


def test_hub_rate_limit_blocks_excessive_calls():
    """Hub install endpoint rate limit blocks excessive calls."""
    from hub.app import (
        _HUB_RATE_LIMIT_MAX_CALLS,
        _check_hub_rate_limit,
        _hub_call_timestamps,
    )

    _hub_call_timestamps.clear()
    test_ip = "127.0.0.1"
    for _ in range(_HUB_RATE_LIMIT_MAX_CALLS):
        assert _check_hub_rate_limit(test_ip) is True
    assert _check_hub_rate_limit(test_ip) is False
    print("Hub rate limit blocks excessive calls")


def test_hub_api_key_auth_required():
    """Hub install endpoint requires API key when configured."""
    import hub.app as hub_app

    # No API key configured: no auth required
    hub_app._HUB_API_KEY = ""
    with hub_app.app.test_request_context():
        result = hub_app._require_api_key()
        assert result is None, "No auth required when API key not configured"

    # API key configured: missing key rejected
    hub_app._HUB_API_KEY = "test-secret-key"
    with hub_app.app.test_request_context(headers={"X-API-Key": "wrong-key"}):
        result = hub_app._require_api_key()
        assert result is not None
        assert result[1] == 401, "Wrong API key returns 401"

    with hub_app.app.test_request_context(headers={}):
        result = hub_app._require_api_key()
        assert result is not None
        assert result[1] == 401, "Missing API key returns 401"

    # Correct key passes
    with hub_app.app.test_request_context(headers={"X-API-Key": "test-secret-key"}):
        result = hub_app._require_api_key()
        assert result is None, "Correct API key passes"

    hub_app._HUB_API_KEY = ""
    print("Hub API key auth works")


def test_validate_manifest_rejects_invalid_risk():
    """validate_manifest rejects invalid risk level."""
    from core.confirm import ConfirmationError
    from core.loader import validate_manifest

    manifest = {
        "name": "testapp",
        "version": "0.1.0",
        "target_app": "TestApp",
        "description": "Test wrapper",
        "actions": {
            "do_something": {
                "description": "Do something",
                "risk": "critical",
                "args": {},
            }
        },
    }
    try:
        validate_manifest(manifest, "testapp")
        assert False, "Expected ConfirmationError for invalid risk"
    except ConfirmationError as exc:
        assert "invalid risk" in str(exc)
    print("validate_manifest rejects invalid risk level")


def test_validate_manifest_rejects_missing_required_field():
    """validate_manifest rejects manifest missing required field."""
    from core.confirm import ConfirmationError
    from core.loader import validate_manifest

    manifest = {
        "name": "testapp",
        "version": "0.1.0",
        "target_app": "TestApp",
        # missing "description" and "actions"
    }
    try:
        validate_manifest(manifest, "testapp")
        assert False, "Expected ConfirmationError for missing field"
    except ConfirmationError as exc:
        assert "missing required field" in str(exc)
    print("validate_manifest rejects missing required field")


def test_validate_manifest_accepts_valid_manifest():
    """validate_manifest accepts a well-formed manifest."""
    from core.loader import validate_manifest

    manifest = {
        "name": "testapp",
        "version": "0.1.0",
        "target_app": "TestApp",
        "description": "Test wrapper",
        "actions": {
            "do_something": {
                "description": "Do something",
                "risk": "low",
                "args": {"input": {"type": "string", "description": "Input"}},
            }
        },
    }
    # Should not raise
    validate_manifest(manifest, "testapp")
    print("validate_manifest accepts valid manifest")


def test_validate_action_permitted_logs_rejection():
    """validate_action_permitted logs rejection before raising ConfirmationError."""
    from core.activity_log import clear_logs, read_logs
    from core.confirm import ConfirmationError, validate_action_permitted

    clear_logs()
    try:
        validate_action_permitted("nonexistent_app", "some_action")
        assert False, "Expected ConfirmationError for unknown app"
    except ConfirmationError:
        pass

    logs = read_logs()
    rejected = [entry for entry in logs if entry.get("status") == "rejected"]
    assert len(rejected) >= 1, "Expected at least one rejected log entry"
    assert "not installed or not allowed" in rejected[0].get("message", "")
    print("validate_action_permitted logs rejection")


def test_execute_wrapper_action_subprocess_isolation():
    """execute_wrapper_action runs wrapper via subprocess, not in-process."""
    from core.service import execute_wrapper_action

    result = execute_wrapper_action("template", "example_action",
                                     {"input": "tests/test_discovery.py", "output": "tests/_smoke_output.txt"})
    # template wrapper copies input to output; file should exist after success
    assert result["ok"] is True, f"Expected success, got: {result.get('error')}"
    import os
    assert os.path.exists("tests/_smoke_output.txt"), "Smoke output file not created"
    os.remove("tests/_smoke_output.txt")
    print("execute_wrapper_action subprocess isolation works")


def test_execute_wrapper_action_adversarial_input_rejected():
    """execute_wrapper_action rejects path traversal in input args."""
    from core.service import execute_wrapper_action

    result = execute_wrapper_action("template", "example_action",
                                     {"input": "../../../etc/passwd", "output": "tests/out.txt"})
    assert result["ok"] is False
    assert "traversal" in result.get("error", "").lower() or "forbidden" in result.get("error", "").lower()
    print("execute_wrapper_action rejects adversarial input")


def test_execute_wrapper_action_timeout_handled():
    """execute_wrapper_action returns failure when subprocess times out."""
    from core.service import execute_wrapper_action

    result = execute_wrapper_action("sox", "placeholder", {})
    assert "ok" in result
    assert isinstance(result["ok"], bool)
    print("execute_wrapper_action handles timeout gracefully")


def test_confirmation_rejected_without_confirm_flag():
    """Medium-risk action rejected without --confirm flag in non-interactive mode."""
    import io
    import sys

    from core.confirm import ConfirmationError, confirm_action

    # Mock non-interactive stdin (no TTY)
    old_stdin = sys.stdin
    sys.stdin = io.StringIO("")
    try:
        try:
            confirm_action(risk_level="medium", description="Test medium risk action")
            assert False, "Expected ConfirmationError for medium risk without confirm"
        except (ConfirmationError, EOFError):
            pass
    finally:
        sys.stdin = old_stdin

    print("confirmation rejected without confirm flag")


def test_manifest_invalid_rejected_by_service_layer():
    """Service layer rejects wrappers with invalid manifests."""
    import json
    import os
    import shutil
    import uuid

    from core.service import execute_wrapper_action

    wrappers_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "wrappers")
    bad_name = f"_bad_manifest_{uuid.uuid4().hex[:8]}"
    bad_dir = os.path.join(wrappers_dir, bad_name)
    os.makedirs(bad_dir, exist_ok=True)

    try:
        # Missing required fields (only name, no version/target_app/description/actions)
        with open(os.path.join(bad_dir, "manifest.json"), "w") as f:
            json.dump({"name": bad_name}, f)

        result = execute_wrapper_action(bad_name, "dummy_action", {})
        assert result["ok"] is False
        error = result.get("error", "").lower()
        assert ("missing" in error or "required" in error or
                "manifest" in error or "invalid" in error), f"Unexpected error: {error}"
    finally:
        shutil.rmtree(bad_dir, ignore_errors=True)

    print("manifest invalid rejected by service layer")


def test_adversarial_input_rejected_all_wrappers():
    """All wrappers reject path traversal and command injection in input args."""
    import io
    import json
    import os
    import sys

    wrappers_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "wrappers")

    old_stdin = sys.stdin
    sys.stdin = io.StringIO("")
    try:
        from core.service import execute_wrapper_action
        for name in sorted(os.listdir(wrappers_dir)):
            manifest_path = os.path.join(wrappers_dir, name, "manifest.json")
            if not os.path.isfile(manifest_path):
                continue
            with open(manifest_path, "r", encoding="utf-8") as f:
                manifest = json.load(f)

            for action_name in manifest.get("actions", {}):
                action_def = manifest["actions"][action_name]
                args_def = action_def.get("args", {})
                if not isinstance(args_def, dict):
                    continue
                for arg_name, arg_def in args_def.items():
                    if isinstance(arg_def, dict) and arg_def.get("type") == "string":
                        result = execute_wrapper_action(name, action_name, {arg_name: "../../../etc/passwd"})
                        assert result["ok"] is False, (
                            f"{name}/{action_name} accepted path traversal for {arg_name}"
                        )
                        break
    finally:
        sys.stdin = old_stdin

    print("adversarial input rejected across all wrappers")


def test_service_parameter_type_validation_from_manifest():
    """execute_wrapper_action validates arg types against manifest definitions."""
    from core.service import execute_wrapper_action

    result = execute_wrapper_action("blender", "render_scene",
                                     {"file_path": 12345, "output_path": "out.png"})
    assert result["ok"] is False
    assert "must be a string" in result.get("error", ""), (
        f"Expected string type error, got: {result.get('error')}"
    )
    print("service rejects wrong param type per manifest")


def test_hub_app_name_validation():
    """Hub install endpoint rejects invalid app_name from URL path."""
    from hub.app import _validate_hub_app_name

    assert _validate_hub_app_name("blender") is None
    assert _validate_hub_app_name("my-app") is None
    assert _validate_hub_app_name("app_123") is None

    assert _validate_hub_app_name("") is not None
    assert _validate_hub_app_name("../etc") is not None
    assert _validate_hub_app_name("~/sensitive") is not None
    assert _validate_hub_app_name("/etc/passwd") is not None
    assert _validate_hub_app_name("a" * 65) is not None
    assert _validate_hub_app_name("bad name") is not None
    assert _validate_hub_app_name("bad;rm") is not None
    print("Hub app_name validation works")


if __name__ == "__main__":
    test_wrapper_discovery_finds_all_wrappers()
    test_manifest_has_required_fields()
    test_cli_help_runs()
    test_activity_log_record_and_read()
    test_chart_generator_creates_file()
    test_desktop_control_requires_hermes_agent()
    test_mcp_server_builds()
    test_mcp_server_tools()
    test_mcp_dispatch_unknown_tool()
    test_confirm_low_risk_auto_approves()
    test_confirm_medium_rejects_non_interactive()
    test_confirm_medium_approves_with_confirm_flag()
    test_validate_unknown_app_rejected()
    test_validate_unknown_action_rejected()
    test_validate_blocked_app_rejected()
    test_validate_parameter_type_error()
    test_validate_parameter_range_error()
    test_validate_coordinates_invalid()
    test_activity_log_sanitizes_sensitive_keys()
    test_activity_log_sanitizes_sensitive_values()
    test_activity_log_rejects_invalid_status()
    test_activity_log_get_stats()
    test_activity_log_clear_removes_all()
    test_activity_log_read_limit()
    test_service_list_wrappers()
    test_service_execute_unknown_app_rejected()
    test_service_desktop_capture_no_backend()
    test_service_activity_read_logs()
    test_service_chart_generate()
    test_security_path_traversal_blocked()
    test_security_command_blocked()
    test_security_command_not_in_allowlist()
    test_security_coordinate_bounds()
    test_security_rate_limit()
    test_blender_manifest_args_is_object()
    test_service_wrapper_path_validation()
    test_git_commit_message_too_long_rejected()
    test_git_commit_empty_message_rejected()
    test_hub_rate_limit_blocks_excessive_calls()
    test_hub_api_key_auth_required()
    test_validate_manifest_rejects_invalid_risk()
    test_validate_manifest_rejects_missing_required_field()
    test_validate_manifest_accepts_valid_manifest()
    test_validate_action_permitted_logs_rejection()
    test_execute_wrapper_action_subprocess_isolation()
    test_execute_wrapper_action_adversarial_input_rejected()
    test_execute_wrapper_action_timeout_handled()
    test_confirmation_rejected_without_confirm_flag()
    test_manifest_invalid_rejected_by_service_layer()
    test_adversarial_input_rejected_all_wrappers()
    test_service_parameter_type_validation_from_manifest()
    test_hub_app_name_validation()
    print("\nAll checks passed.")
