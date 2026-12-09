"""Load deskbridge wrappers from the wrappers/ directory."""

import importlib
import json
import os

from core.confirm import ConfirmationError


VALID_RISK_LEVELS = {"low", "medium", "high"}


def validate_manifest(manifest: dict, app_name: str) -> None:
    """Validate wrapper manifest schema.

    Raises ConfirmationError if the manifest is malformed.
    """
    if not isinstance(manifest, dict):
        raise ConfirmationError(
            f"Wrapper '{app_name}': manifest must be a JSON object"
        )

    required_fields = ("name", "version", "target_app", "description", "actions")
    for field in required_fields:
        if field not in manifest:
            raise ConfirmationError(
                f"Wrapper '{app_name}': missing required field '{field}'"
            )

    actions = manifest.get("actions")
    if not isinstance(actions, dict):
        raise ConfirmationError(
            f"Wrapper '{app_name}': 'actions' must be an object"
        )

    for action_name, action_def in actions.items():
        if not isinstance(action_def, dict):
            raise ConfirmationError(
                f"Wrapper '{app_name}': action '{action_name}' must be an object"
            )

        for req in ("description", "risk", "args"):
            if req not in action_def:
                raise ConfirmationError(
                    f"Wrapper '{app_name}': action '{action_name}' "
                    f"missing required field '{req}'"
                )

        risk = action_def.get("risk")
        if risk not in VALID_RISK_LEVELS:
            raise ConfirmationError(
                f"Wrapper '{app_name}': action '{action_name}' "
                f"has invalid risk '{risk}' (must be low/medium/high)"
            )

        args = action_def.get("args")
        if isinstance(args, dict):
            for arg_name, arg_def in args.items():
                if not isinstance(arg_def, dict):
                    raise ConfirmationError(
                        f"Wrapper '{app_name}': action '{action_name}' "
                        f"arg '{arg_name}' must be an object"
                    )
                if "type" not in arg_def or "description" not in arg_def:
                    raise ConfirmationError(
                        f"Wrapper '{app_name}': action '{action_name}' "
                        f"arg '{arg_name}' must have 'type' and 'description'"
                    )
        elif not isinstance(args, list):
            raise ConfirmationError(
                f"Wrapper '{app_name}': action '{action_name}' "
                f"'args' must be a list or object"
            )


def load_wrapper(app_name: str):
    """Load manifest and CLI module for a given app wrapper.

    Returns (manifest, cli_module).
    """
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    wrapper_dir = os.path.join(base_dir, "wrappers", app_name)
    manifest_path = os.path.join(wrapper_dir, "manifest.json")

    if not os.path.exists(manifest_path):
        raise FileNotFoundError(f"Wrapper manifest not found: {manifest_path}")

    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    validate_manifest(manifest, app_name)

    cli_module = importlib.import_module(f"wrappers.{app_name}.cli")
    return manifest, cli_module