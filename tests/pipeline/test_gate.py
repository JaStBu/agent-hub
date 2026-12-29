import copy
import json
from pathlib import Path

import pytest

from pipeline import gate

FIXTURES = Path(__file__).parent / "fixtures"


def load(name):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


@pytest.fixture
def issue_event():
    return load("event-issue.json")


@pytest.fixture
def pull_event():
    return load("event-pull.json")


def issue_target(event):
    return gate.Target(issue=copy.deepcopy(event["issue"]))


def pull_target(event, source_association="OWNER"):
    source = {"html_url": "https://github.com/octo/repo/issues/7", "author_association": source_association}
    return gate.Target(issue={"state": "open"}, pull=copy.deepcopy(event["pull_request"]), source_issue=source)


def decide(event_name, event, target, inputs=None, permission="admin", allowed=(), open_prs=(), **kwargs):
    return gate.decide(
        event_name,
        event,
        inputs or {},
        permission,
        list(allowed),
        list(open_prs),
        target=target,
        default_sha="dddd",
        **kwargs,
    )


def test_plan_label(issue_event):
    decision = decide("issues", issue_event, issue_target(issue_event))
    assert decision.refusal == ""
    assert (decision.task, decision.role, decision.kind, decision.number) == ("plan", "planner", "issue", "7")
    assert (decision.branch, decision.base_ref, decision.base_sha) == ("", "main", "dddd")
    assert decision.issue_author_trusted
    assert decision.source_url.endswith("/issues/7")


@pytest.mark.parametrize(
    ("label", "task", "role"),
    [
        ("ai:replan", "replan", "planner"),
        ("ai:implement", "implement", "implementer"),
        ("ai:lessons", "lessons", "lessons"),
    ],
)
def test_pull_request_labels(pull_event, label, task, role):
    pull_event["label"]["name"] = label
    decision = decide("pull_request", pull_event, pull_target(pull_event))
    assert decision.refusal == ""
    assert (decision.task, decision.role, decision.number) == (task, role, "8")
    assert decision.branch == "ai/7-version-flag"
    assert decision.base_sha == "aaaa"
    assert decision.plan_path == "docs/plans/version-flag.md"


@pytest.mark.parametrize("task", ["replan", "implement", "review", "lessons"])
def test_dispatch_on_pull_request(pull_event, task):
    decision = decide("workflow_dispatch", pull_event, pull_target(pull_event), inputs={"task": task, "number": " #8 "})
    assert (decision.refusal, decision.task, decision.number) == ("", task, "8")


def test_dispatch_setup_labels_needs_no_number(pull_event):
    decision = decide("workflow_dispatch", pull_event, None, inputs={"task": "setup-labels", "number": ""})
    assert (decision.refusal, decision.task) == ("", "setup-labels")


def test_status_label_is_no_task(pull_event):
    pull_event["label"]["name"] = "ai:running"
    decision = decide("pull_request", pull_event, pull_target(pull_event))
    assert decision.refusal and decision.task == ""


def test_untrusted_issue_author(pull_event):
    assert not decide("pull_request", pull_event, pull_target(pull_event, "NONE")).issue_author_trusted
    target = pull_target(pull_event)
    target.source_issue = None
    assert not decide("pull_request", pull_event, target).issue_author_trusted


@pytest.mark.parametrize("permission", ["read", "none", ""])
def test_refuses_without_write_permission(issue_event, permission):
    decision = decide("issues", issue_event, issue_target(issue_event), permission=permission)
    assert "write permission" in decision.refusal
    assert decision.number == "7"


def test_allowed_users(issue_event):
    target = issue_target(issue_event)
    assert decide("issues", issue_event, target, allowed=["OCTO"]).refusal == ""
    assert "allowed-users" in decide("issues", issue_event, target, allowed=["someone"]).refusal
    issue_event["sender"]["login"] = "collaborator"
    assert "allowed-users" in decide("issues", issue_event, target).refusal


def test_refuses_wrong_target_kind(issue_event, pull_event):
    issue_event["label"]["name"] = "ai:implement"
    assert "is an issue" in decide("issues", issue_event, issue_target(issue_event)).refusal
    pull_event["label"]["name"] = "ai:plan"
    assert "is a pull request" in decide("pull_request", pull_event, pull_target(pull_event)).refusal


@pytest.mark.parametrize("head_repo", [{"full_name": "evil/repo"}, None])
def test_refuses_fork(pull_event, head_repo):
    pull_event["pull_request"]["head"]["repo"] = head_repo
    assert "forks" in decide("pull_request", pull_event, pull_target(pull_event)).refusal


@pytest.mark.parametrize("branch", ["feature/x", "ai/x-slug", "ai/7", "ai/7-../../etc", "ai/7-Slug", "xai/7-slug"])
def test_refuses_foreign_branch(pull_event, branch):
    pull_event["pull_request"]["head"]["ref"] = branch
    assert "branch" in decide("pull_request", pull_event, pull_target(pull_event)).refusal


def test_refuses_plan_if_ai_pr_exists(issue_event):
    prs = [{"number": 12, "head": {"ref": "ai/7-other"}}]
    assert "#12" in decide("issues", issue_event, issue_target(issue_event), open_prs=prs).refusal
    prs = [{"number": 12, "head": {"ref": "ai/70-other"}}]
    assert decide("issues", issue_event, issue_target(issue_event), open_prs=prs).refusal == ""


def test_refuses_closed_target_except_lessons(pull_event):
    target = pull_target(pull_event)
    target.issue["state"] = "closed"
    assert "not open" in decide("pull_request", pull_event, target).refusal
    pull_event["label"]["name"] = "ai:lessons"
    assert decide("pull_request", pull_event, target).refusal == ""


@pytest.mark.parametrize("number", ["", "abc", "0", "1; rm -rf /", "../1"])
def test_refuses_bad_number(pull_event, number):
    decision = decide("workflow_dispatch", pull_event, None, inputs={"task": "review", "number": number})
    assert "needs the number" in decision.refusal
    assert decision.number == ""


def test_refuses_missing_target(pull_event):
    decision = decide("workflow_dispatch", pull_event, None, inputs={"task": "review", "number": "99"})
    assert "does not exist" in decision.refusal


def test_refuses_plans_skill(issue_event):
    decision = decide("issues", issue_event, issue_target(issue_event), pattern="")
    assert "`Plans`" in decision.refusal


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        ("- Plans: `docs/plans/<slug>.md`", "docs/plans/<slug>.md"),
        ("- **Plans:** `plans/<slug>.md` (deleted before merge)", "plans/<slug>.md"),
        ("- Plans: skill `plan-cr`", ""),
        ("- Plans: `/etc/<slug>.md`", ""),
        ("- Plans: `../<slug>.md`", ""),
        ("- Checks: none", gate.DEFAULT_PLANS),
    ],
)
def test_plans_pattern(line, expected):
    assert (
        gate.plans_pattern(f"# R\n\n- Plans: `wrong/<slug>.md`\n\n## Agent profile\n\n{line}\n\n## Docs\n") == expected
    )
