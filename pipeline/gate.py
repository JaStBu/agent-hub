"""Decide whether an event may start a run, and which one."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

TRUSTED_ASSOCIATIONS = frozenset({"OWNER", "MEMBER", "COLLABORATOR"})
WRITE_PERMISSIONS = frozenset({"admin", "maintain", "write"})
DEFAULT_PLANS = "docs/plans/<slug>.md"
SLUG = r"[a-z0-9]+(?:-[a-z0-9]+)*"
BRANCH_RE = re.compile(rf"ai/([1-9][0-9]*)-({SLUG})")
PLANS_RE = re.compile(r"(?:[A-Za-z0-9_.-]+/)*[A-Za-z0-9_.-]*<slug>\.md")
NUMBER_RE = re.compile(r"[1-9][0-9]{0,9}")

# task -> (target kind, role)
TASKS = {
    "plan": ("issue", "planner"),
    "replan": ("pr", "planner"),
    "implement": ("pr", "implementer"),
    "review": ("pr", "reviewer"),
    "lessons": ("pr", "lessons"),
    "setup-labels": ("", ""),
}
TRIGGER_LABELS = {
    "ai:plan": "plan",
    "ai:replan": "replan",
    "ai:implement": "implement",
    "ai:lessons": "lessons",
}


@dataclass
class Decision:
    task: str = ""
    role: str = ""
    number: str = ""
    kind: str = ""
    branch: str = ""
    base_ref: str = ""
    base_sha: str = ""
    plan_path: str = ""
    plans_pattern: str = ""
    source_url: str = ""
    issue_author_trusted: bool = False
    refusal: str = ""


@dataclass
class Target:
    """Live data of the issue or PR, fetched from the API."""

    issue: dict[str, Any]
    pull: dict[str, Any] | None = None
    source_issue: dict[str, Any] | None = None


def profile_value(agents_md: str, key: str) -> str:
    """Return a value of the '## Agent profile' section, without backticks and trailing remarks."""
    in_profile = False
    for line in agents_md.splitlines():
        if line.startswith("## "):
            in_profile = line.strip().lower() == "## agent profile"
            continue
        match = re.match(rf"\s*[-*]\s+\**{re.escape(key)}\**\s*:\**\s*(.+)", line)
        if in_profile and match:
            value = match.group(1).strip()
            quoted = re.match(r"`([^`]*)`", value)
            return quoted.group(1).strip() if quoted else value
    return ""


def plans_pattern(agents_md: str) -> str:
    """Return the plan path pattern, or '' if the profile names something else (e.g. a skill)."""
    value = profile_value(agents_md, "Plans") or DEFAULT_PLANS
    if not PLANS_RE.fullmatch(value) or ".." in value.split("/"):
        return ""
    return value


def split_list(value: str) -> list[str]:
    return [item for item in re.split(r"[\s,]+", value) if item]


def requested(event_name: str, event: dict[str, Any], inputs: dict[str, str]) -> tuple[str, str, str]:
    """Return (task, number, kind of the event's target; '' for a dispatch)."""
    if event_name == "workflow_dispatch":
        return inputs.get("task", ""), inputs.get("number", "").strip().lstrip("#"), ""
    label = (event.get("label") or {}).get("name", "")
    if event_name == "issues":
        return TRIGGER_LABELS.get(label, ""), str(event["issue"]["number"]), "issue"
    if event_name == "pull_request":
        return TRIGGER_LABELS.get(label, ""), str(event["pull_request"]["number"]), "pr"
    return "", "", ""


def decide(
    event_name: str,
    event: dict[str, Any],
    inputs: dict[str, str],
    sender_permission: str,
    allowed_users: list[str],
    open_ai_prs: list[dict[str, Any]],
    *,
    target: Target | None = None,
    pattern: str = DEFAULT_PLANS,
    default_sha: str = "",
) -> Decision:
    task, number, _ = requested(event_name, event, inputs)
    if task not in TASKS:
        return Decision(refusal="This event does not name a pipeline task.")
    kind, role = TASKS[task]
    decision = Decision(task=task, role=role, kind=kind, plans_pattern=pattern)
    if kind and NUMBER_RE.fullmatch(number):
        decision.number = number
    repository = event["repository"]

    def refuse(reason: str) -> Decision:
        decision.refusal = reason
        return decision

    allowed = {user.lower() for user in allowed_users or [repository["owner"]["login"]]}
    if event["sender"]["login"].lower() not in allowed:
        return refuse("The user who started this run is not in `allowed-users`.")
    if sender_permission not in WRITE_PERMISSIONS:
        return refuse("The user who started this run has no write permission.")
    if task == "setup-labels":
        return decision
    if not decision.number:
        return refuse(f"Task `{task}` needs the number of an issue or pull request.")
    if target is None or not target.issue:
        return refuse(f"#{number} does not exist.")
    is_pull = target.pull is not None
    if kind == "issue" and is_pull:
        return refuse(f"Task `{task}` works on issues, but #{number} is a pull request.")
    if kind == "pr" and not is_pull:
        return refuse(f"Task `{task}` works on pull requests, but #{number} is an issue.")
    if not pattern:
        return refuse("The `Plans` key of the Agent profile is not a path pattern like `docs/plans/<slug>.md`.")
    if target.issue.get("state") != "open" and task != "lessons":
        return refuse(f"#{number} is not open.")

    if kind == "issue":
        prefix = f"ai/{number}-"
        existing = [pr for pr in open_ai_prs if pr["head"]["ref"].startswith(prefix)]
        if existing:
            return refuse(f"#{existing[0]['number']} already plans this issue. Use `ai:replan` there.")
        source: dict[str, Any] | None = target.issue
        decision.base_ref = repository["default_branch"]
        decision.base_sha = default_sha
    else:
        pull = target.pull or {}
        head = pull["head"]
        if (head.get("repo") or {}).get("full_name") != repository["full_name"]:
            return refuse("Pull requests from forks are not supported.")
        match = BRANCH_RE.fullmatch(head["ref"])
        if not match:
            return refuse("The pull request branch does not match `ai/<issue>-<slug>`.")
        decision.branch = head["ref"]
        decision.base_ref = pull["base"]["ref"]
        decision.base_sha = head["sha"]
        # The branch slug is the plan file name, so the path never depends on PR content.
        decision.plan_path = pattern.replace("<slug>", match.group(2))
        source = target.source_issue
    if source:
        decision.source_url = source.get("html_url", "")
        decision.issue_author_trusted = source.get("author_association") in TRUSTED_ASSOCIATIONS
    return decision
