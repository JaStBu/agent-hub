import json

import pytest

from pipeline import models

HUB = {"roles": {role: {"model": f"openrouter/hub/{role}"} for role in models.ROLES}}


def test_resolution_order():
    repo = {"models": {"planner": {"model": "openrouter/repo/p"}, "reviewer": "openrouter/repo/r"}}
    caller = json.dumps({"planner": "openrouter/caller/p"})
    assert models.resolve(HUB, None, "", "", "planner") == "openrouter/hub/planner"
    assert models.resolve(HUB, repo, "", "", "planner") == "openrouter/repo/p"
    assert models.resolve(HUB, repo, caller, "", "planner") == "openrouter/caller/p"
    assert models.resolve(HUB, repo, caller, "openrouter/x/y#high", "planner") == "openrouter/x/y#high"
    assert models.resolve(HUB, repo, caller, "", "reviewer") == "openrouter/repo/r"
    assert models.resolve(HUB, repo, caller, "", "implementer") == "openrouter/hub/implementer"


@pytest.mark.parametrize(
    ("repo", "caller", "dispatch"),
    [
        (None, "", "anthropic/claude"),
        (None, "", "openrouter/a/b\nX=1"),
        (None, "", "openrouter/a/b $(id)"),
        (None, "{", ""),
        (None, '["openrouter/a/b"]', ""),
        (None, '{"tester": "openrouter/a/b"}', ""),
        ({"models": {"planner": 1}}, "", ""),
        (["x"], "", ""),
    ],
)
def test_invalid_model(repo, caller, dispatch):
    with pytest.raises(models.ModelError):
        models.resolve(HUB, repo, caller, dispatch, "planner")


@pytest.mark.parametrize(
    ("task", "allow", "trusted", "expected"),
    [
        ("plan", True, True, "allow"),
        ("replan", True, True, "allow"),
        ("plan", True, False, "deny"),
        ("plan", False, True, "deny"),
        ("implement", True, True, "deny"),
        ("review", True, True, "deny"),
        ("lessons", True, True, "deny"),
    ],
)
def test_webfetch_rule_is_last(task, allow, trusted, expected):
    base = {"permissions": [{"action": "*", "resource": "*", "effect": "allow"}]}
    config = json.loads(models.build_opencode_config(base, models.web_allowed(task, allow, trusted)))
    assert config["permissions"][-1] == {"action": "webfetch", "resource": "*", "effect": expected}
    assert config["permissions"][0] == base["permissions"][0]
    assert len(base["permissions"]) == 1


def test_planner_may_edit_the_repo_plan_path():
    config = json.loads(models.build_opencode_config({}, False, "plans/*.md"))
    rule = {"action": "edit", "resource": "plans/*.md", "effect": "allow"}
    assert config["agents"]["planner"]["permissions"] == [rule]
