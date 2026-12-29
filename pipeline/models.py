"""Model selection per role and the OpenCode config of one run."""

from __future__ import annotations

import json
import re
from typing import Any

ROLES = ("planner", "implementer", "reviewer", "lessons")
# Keep in sync with skills/docs-audit/scripts/check_agent_setup.py.
MODEL_RE = re.compile(r"openrouter/[a-z0-9._-]+/[a-z0-9._:-]+(#[a-z0-9_-]+)?")


class ModelError(ValueError):
    """A model setting is malformed."""


def _layer(data: Any, source: str) -> dict[str, str]:
    """Normalize ``{role: model}`` or ``{role: {"model": model}}``."""
    if not data:
        return {}
    if not isinstance(data, dict):
        raise ModelError(f"{source}: models must be an object")
    layer = {}
    for role, entry in data.items():
        if role not in ROLES:
            raise ModelError(f"{source}: unknown role {role!r}")
        model = entry.get("model") if isinstance(entry, dict) else entry
        layer[role] = validate(model, f"{source}: {role}")
    return layer


def validate(model: Any, source: str) -> str:
    if not isinstance(model, str) or not MODEL_RE.fullmatch(model):
        raise ModelError(f"{source}: invalid model {model!r}, expected openrouter/<vendor>/<model>[#variant]")
    return model


def resolve(hub_cfg: Any, repo_cfg: Any, caller_json: str, dispatch_model: str, role: str) -> str:
    """Return the model of a role; later sources win: hub, repo, caller input, dispatch input."""
    try:
        caller = json.loads(caller_json) if caller_json.strip() else {}
    except ValueError as error:
        raise ModelError(f"input models: invalid JSON: {error}") from error
    if repo_cfg and not isinstance(repo_cfg, dict):
        raise ModelError(".agents/agent-hub.json: must be an object")
    merged = {
        **_layer(hub_cfg.get("roles"), "config/models.json"),
        **_layer((repo_cfg or {}).get("models"), ".agents/agent-hub.json"),
        **_layer(caller, "input models"),
    }
    if dispatch_model.strip():
        return validate(dispatch_model.strip(), "input model")
    if role not in merged:
        raise ModelError(f"no model configured for role {role!r}")
    return merged[role]


def web_allowed(task: str, allow_web: bool, issue_author_trusted: bool) -> bool:
    return task in ("plan", "replan") and allow_web and issue_author_trusted


def build_opencode_config(base: dict[str, Any], allow_web: bool, plan_glob: str = "") -> str:
    """Return the compact JSON for OPENCODE_CONFIG_CONTENT; the webfetch rule comes last and therefore wins."""
    config = dict(base)
    config["permissions"] = [
        *base.get("permissions", []),
        {"action": "websearch", "resource": "*", "effect": "deny"},
        {"action": "webfetch", "resource": "*", "effect": "allow" if allow_web else "deny"},
    ]
    if plan_glob:
        rule = {"action": "edit", "resource": plan_glob, "effect": "allow"}
        config["agents"] = {**base.get("agents", {}), "planner": {"permissions": [rule]}}
    return json.dumps(config, separators=(",", ":"))
