"""Validate what an agent produced before anything is pushed. Runs in jobs that hold a write token."""

from __future__ import annotations

import os
import re
import subprocess
from dataclasses import dataclass, field
from typing import Any

from .gate import SLUG
from .report import SECRET_RE, TRAILERS

BUNDLE_REF = "refs/agent/result"
MAX_BUNDLE_BYTES = 20 * 1024 * 1024
MAX_SLUG = 60
DEFAULT_PROTECTED = (
    ".github/**",
    "opencode.json",
    "opencode.jsonc",
    ".opencode/**",
    ".agents/agent-hub.json",
    "tools.json",
    "renovate.json",
    "secops.json",
    "sast.json",
)
PASSED = frozenset({"success", "neutral", "skipped"})


def protected_globs(extra: str) -> list[str]:
    """The defaults plus the caller's globs; defaults cannot be removed."""
    return [*DEFAULT_PROTECTED, *(item for item in re.split(r"[\s,]+", extra) if item)]


def glob_regex(glob: str, below: bool = True) -> re.Pattern[str]:
    """``**`` crosses directories, ``*`` and ``?`` do not. ``below`` also matches everything under the path."""
    out = ""
    index = 0
    while index < len(glob):
        if glob.startswith("**/", index):
            out += "(?:.*/)?"
            index += 3
        elif glob.startswith("**", index):
            out += ".*"
            index += 2
        else:
            char = glob[index]
            out += {"*": "[^/]*", "?": "[^/]"}.get(char, re.escape(char))
            index += 1
    return re.compile(out + ("(?:/.*)?" if below else ""), re.DOTALL | re.IGNORECASE)


def parents(glob: str) -> list[str]:
    """Return the directories above a glob: replacing one by a symlink would redirect the protected path."""
    parts = glob.split("/")[:-1]
    if "**" in parts:
        parts = parts[: parts.index("**")]
    return ["/".join(parts[: index + 1]) for index in range(len(parts))]


def check_changes(changed_paths: list[str], globs: list[str], max_files: int = 200) -> list[str]:
    """Return the violations as readable lines."""
    patterns = [glob_regex(glob) for glob in globs]
    patterns += [glob_regex(parent, below=False) for glob in globs for parent in parents(glob)]
    violations = [
        f"protected path: `{printable(path)}`"
        for path in changed_paths
        if any(pattern.fullmatch(path) for pattern in patterns)
    ]
    if len(changed_paths) > max_files:
        violations.append(f"too many changed files: {len(changed_paths)} (max {max_files})")
    return violations


def printable(path: str) -> str:
    return re.sub(r"[^\w./ @+-]", "?", path)[:200]


@dataclass
class Verified:
    tip: str = ""
    changed: list[str] = field(default_factory=list)
    problems: list[str] = field(default_factory=list)


class Git:
    def __init__(self, repo: str) -> None:
        self.repo = repo

    def run(self, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
        env = dict(os.environ, LC_ALL="C", GIT_TERMINAL_PROMPT="0")
        return subprocess.run(
            ["git", "-C", self.repo, *args],
            check=check,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=env,
        )

    def out(self, *args: str) -> str:
        return self.run(*args).stdout

    def ok(self, *args: str) -> bool:
        return self.run(*args, check=False).returncode == 0


def verify_bundle(
    repo: str,
    bundle: str,
    base: str,
    expected_head: str,
    globs: list[str],
    only_plan: str = "",
) -> Verified:
    """Import the bundle into ``repo`` as BUNDLE_REF and check it.

    ``only_plan`` is a plan path or pattern; if set, nothing else may change.
    """
    git = Git(repo)
    bundle = os.path.abspath(bundle)
    if os.path.getsize(bundle) > MAX_BUNDLE_BYTES:
        return Verified(problems=["the bundle is too large"])
    if base != expected_head:
        return Verified(problems=["the branch changed while the agent was running"])
    if not git.ok("bundle", "verify", bundle):
        return Verified(problems=["the bundle is invalid or does not build on the expected commit"])
    heads = [line.split(" ", 1)[1] for line in git.out("bundle", "list-heads", bundle).splitlines()]
    if heads != [BUNDLE_REF]:
        return Verified(problems=["the bundle contains unexpected refs"])
    refspec = f"+{BUNDLE_REF}:{BUNDLE_REF}"
    if not git.ok("-c", "fetch.fsckObjects=true", "fetch", "--quiet", "--no-tags", bundle, refspec):
        return Verified(problems=["the bundle contains invalid objects"])
    tip = git.out("rev-parse", "--verify", f"{BUNDLE_REF}^{{commit}}").strip()
    if tip == base or not git.ok("merge-base", "--is-ancestor", base, tip):
        return Verified(tip=tip, problems=["the result does not descend from the expected commit"])
    # Without --no-renames a moved protected file would be listed only under its new name.
    names = git.out("diff", "--name-only", "--no-renames", "-z", base, tip)
    changed = [name for name in names.split("\0") if name]
    problems = check_changes(changed, globs)
    if only_plan:
        allowed = re.compile(SLUG.join(re.escape(part) for part in only_plan.split("<slug>")))
        problems += [
            f"only the plan file may change: `{printable(path)}`" for path in changed if not allowed.fullmatch(path)
        ]
        if len(changed) != 1 and not problems:
            problems.append("exactly one plan file must change")
    log = git.out("log", "-p", "-m", "-U0", "--no-color", "--no-ext-diff", "--no-textconv", f"{base}..{tip}")
    # Removing a leaked key must stay possible.
    if any(SECRET_RE.search(line) for line in log.splitlines() if not line.startswith("-")):
        problems.append("the commits contain something that looks like an API key or token")
    return Verified(tip=tip, changed=changed, problems=problems)


def slug_of(path: str, pattern: str) -> str:
    """Return the slug of a plan path, or '' if it does not fit the pattern."""
    prefix, suffix = pattern.split("<slug>")
    match = re.fullmatch(f"{re.escape(prefix)}({SLUG}){re.escape(suffix)}", path)
    slug = match.group(1) if match else ""
    return slug if len(slug) <= MAX_SLUG else ""


def plan_status(text: str) -> str:
    """Return the value of the plan's ``Status:`` header, which precedes the first section."""
    for line in text.splitlines():
        if line.startswith("## "):
            break
        match = re.match(r"\**Status\**\s*:\**\s*`?([a-z-]+)", line)
        if match:
            return match.group(1) if match.group(1) in TRAILERS["Status"] else ""
    return ""


def plan_title(text: str, fallback: str) -> str:
    for line in text.splitlines():
        if line.startswith("# "):
            title = " ".join(line[2:].split())
            return title[:200] or fallback
    return fallback


def summarize_checks(
    check_runs: list[dict[str, Any]],
    statuses: list[dict[str, Any]],
    own_run_id: str,
) -> tuple[list[str], list[str], int]:
    """Return (pending, failed, total) of a commit's checks, without this pipeline's own jobs.

    Earlier pipeline runs leave check runs on the same commit. Their jobs are named
    ``<caller job> / <job>`` like the current run's, so that prefix identifies them.
    """
    own = f"/actions/runs/{own_run_id}/"
    prefixes = tuple(
        {
            run["name"].split(" / ")[0] + " / "
            for run in check_runs
            if own in (run.get("details_url") or "") and " / " in run["name"]
        }
    )
    states: list[tuple[str, str | None]] = []
    for run in check_runs:
        if own in (run.get("details_url") or "") or run["name"].startswith(prefixes):
            continue
        states.append((run["name"], run.get("conclusion") if run["status"] == "completed" else None))
    for status in statuses:
        states.append((status["context"], None if status["state"] == "pending" else status["state"]))
    pending = [name for name, state in states if state is None]
    failed = [name for name, state in states if state is not None and state not in PASSED]
    return pending, failed, len(states)
