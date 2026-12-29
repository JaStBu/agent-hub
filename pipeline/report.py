"""Turn an OpenCode run log into a report, a comment and a status label."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any

MAX_MESSAGE = 60000
MARKER_RE = re.compile(r"\A<!-- agent-hub:run ((?:[a-z]+=[^\s<>]* )+)-->")
MARKER_KEYS = ("task", "run", "sha", "plan", "result", "at")
TRAILERS = {
    "Result": ("complete", "blocked"),
    "Verdict": ("pass", "blockers"),
    "Status": ("draft", "needs-input", "ready"),
}
TRAILER_RE = re.compile(r"[\s*_`>#-]*(Result|Verdict|Status)[*_`]*\s*:[\s*_`]*([a-z-]+)[\s*_`.]*")
# Artifacts and comments are not masked by GitHub and are public in public repos.
SECRET_RE = re.compile(r"sk-or-[A-Za-z0-9_-]{20,}|github_pat_[A-Za-z0-9_]{20,}|gh[pousr]_[A-Za-z0-9]{20,}")


@dataclass
class RunSummary:
    message: str = ""
    cost: float = 0.0
    tokens: dict[str, int] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)
    trailers: dict[str, str] = field(default_factory=dict)


def redact(text: str) -> str:
    return SECRET_RE.sub("[redacted]", text)


def truncate(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    note = f"\n\n[truncated: {len(text) - limit} more characters]"
    return text[: limit - len(note)] + note


def parse_trailers(message: str) -> dict[str, str]:
    """Return the last valid value of each trailer line."""
    found = {}
    for line in message.splitlines():
        match = TRAILER_RE.fullmatch(line)
        if match and match.group(2) in TRAILERS[match.group(1)]:
            found[match.group(1)] = match.group(2)
    return found


def parse_run(jsonl: str) -> RunSummary:
    """Parse `opencode run --format json` output; unknown events and broken lines are ignored."""
    summary = RunSummary()
    texts: dict[str, dict[str, str]] = {}
    last_message = ""
    for line in jsonl.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if not isinstance(event, dict):
            continue
        raw_part = event.get("part")
        part: dict[str, Any] = raw_part if isinstance(raw_part, dict) else {}
        kind = event.get("type")
        if kind == "step_finish":
            summary.cost += float(part.get("cost") or 0)
            add_tokens(summary.tokens, part.get("tokens") or {})
        elif kind == "text":
            last_message = str(part.get("messageID", ""))
            parts = texts.setdefault(last_message, {})
            key = str(part.get("id", ""))
            parts[key] = parts.get(key, "") + str(part.get("text", ""))
        elif kind == "error":
            error = event.get("error")
            message = error.get("message") if isinstance(error, dict) else error
            summary.errors.append(str(message or "unknown error"))
    summary.message = "\n\n".join(texts.get(last_message, {}).values()).strip()
    summary.trailers = parse_trailers(summary.message)
    return summary


def add_tokens(total: dict[str, int], tokens: dict[str, Any]) -> None:
    cache = tokens.get("cache") or {}
    values = {
        "input": tokens.get("input"),
        "output": tokens.get("output"),
        "reasoning": tokens.get("reasoning"),
        "cache_read": cache.get("read"),
        "cache_write": cache.get("write"),
    }
    for key, value in values.items():
        total[key] = total.get(key, 0) + int(value or 0)


def outcome(task: str, summary: RunSummary, exit_code: int, plan_state: str = "") -> str:
    """Return the result value of a run."""
    if exit_code != 0 or summary.errors:
        return "failed"
    if task in ("plan", "replan"):
        return plan_state or "failed"
    if task == "implement":
        return summary.trailers.get("Result", "blocked")
    if task == "review":
        return summary.trailers.get("Verdict", "failed")
    return "done" if summary.message else "failed"


def render_marker(fields: dict[str, str]) -> str:
    values = {key: re.sub(r"[\s<>]", "", fields.get(key, "")) for key in MARKER_KEYS}
    return "<!-- agent-hub:run " + " ".join(f"{key}={value}" for key, value in values.items()) + " -->"


def parse_marker(body: str) -> dict[str, str]:
    """Return the marker fields; only a marker at the very start of the comment counts."""
    match = MARKER_RE.match(body)
    if not match:
        return {}
    return dict(item.split("=", 1) for item in match.group(1).split())


def render_comment(
    summary: RunSummary,
    task: str,
    model: str,
    run_url: str,
    marker_fields: dict[str, str],
    notes: str = "",
) -> str:
    result = marker_fields.get("result", "")
    parts = [render_marker({**marker_fields, "task": task}), f"### AI {task}: {result or 'unknown'}"]
    if notes.strip():
        parts.append(notes.strip())
    if summary.errors:
        parts.append("Errors:\n\n" + "\n".join(f"- {truncate(' '.join(e.split()), 500)}" for e in summary.errors[:5]))
    if summary.message:
        parts.append(
            f"<details open>\n<summary>Agent report</summary>\n\n{truncate(summary.message, MAX_MESSAGE)}\n\n</details>"
        )
    tokens = summary.tokens
    # With prompt caching, `input` alone is only the uncached remainder.
    total_in = sum(tokens.get(key, 0) for key in ("input", "cache_read", "cache_write"))
    usage = f" ({total_in} in, {tokens.get('output', 0)} out)" if tokens else ""
    parts.append(f"Model `{model}` · cost ${summary.cost:.4f}{usage} · [run]({run_url})")
    return redact("\n\n".join(parts)) + "\n"


def status_label(task: str, jobs: dict[str, str], result: str, ready: bool, draft: bool) -> str:
    """Return the status label after a run, or ''.

    ``jobs`` maps job names to their results. ``draft`` is false if the repo does not
    support draft PRs; `ai:blocked` then marks a PR that must not be merged yet.
    """
    if result == "needs-input":
        return "ai:needs-input"
    if result == "failed" or any(value in ("failure", "cancelled") for value in jobs.values()):
        return "ai:failed"
    if result in ("blocked", "refused"):
        return "ai:blocked"
    if task == "implement" and not ready:
        return "ai:blocked"
    if task in ("plan", "replan") and not draft:
        return "ai:blocked"
    return ""
