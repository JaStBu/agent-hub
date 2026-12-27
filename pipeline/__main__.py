"""Command line of the pipeline package.

Run it from the hub checkout (never from the target repo, whose files could shadow
this package). Inputs are files and environment variables; results go to the named
files and to $GITHUB_OUTPUT. Exit codes: 0 ok, 1 error, 2 refused.
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import os
import sys
import uuid
from typing import Any

from . import context, gate, models, publish, report

HUB = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def env(name: str) -> str:
    return os.environ.get(name, "")


def read(path: str, default: str = "") -> str:
    if not os.path.isfile(path):
        return default
    with open(path, encoding="utf-8", errors="replace") as handle:
        return handle.read()


def read_json(path: str) -> Any:
    text = read(path)
    return json.loads(text) if text.strip() else None


def read_list(path: str) -> list[dict[str, Any]]:
    """Read a list; `gh api --paginate --slurp` wraps the pages in another list."""
    items: list[dict[str, Any]] = []
    for item in read_json(path) or []:
        items.extend(item if isinstance(item, list) else [item])
    return items


def write(path: str, text: str) -> None:
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


def output(**values: Any) -> None:
    lines = []
    for key, value in values.items():
        text = str(value).lower() if isinstance(value, bool) else str(value)
        if "\n" in text:
            delimiter = f"EOF_{uuid.uuid4().hex}"
            lines.append(f"{key}<<{delimiter}\n{text}\n{delimiter}\n")
        else:
            lines.append(f"{key}={text}\n")
    path = env("GITHUB_OUTPUT")
    if path:
        with open(path, "a", encoding="utf-8") as handle:
            handle.writelines(lines)
    else:
        sys.stdout.writelines(lines)


def cmd_gate(args: argparse.Namespace) -> int:
    data = args.data
    issue = read_json(os.path.join(data, "issue.json"))
    target = None
    if issue:
        target = gate.Target(
            issue=issue,
            pull=read_json(os.path.join(data, "pull.json")),
            source_issue=read_json(os.path.join(data, "source-issue.json")),
        )
    repository = env("GITHUB_REPOSITORY").lower()
    open_prs = [
        pr
        for pr in read_list(os.path.join(data, "open-pulls.json"))
        if ((pr["head"].get("repo") or {}).get("full_name") or "").lower() == repository
    ]
    decision = gate.decide(
        env("GITHUB_EVENT_NAME"),
        json.loads(read(env("GITHUB_EVENT_PATH"))),
        {"task": env("DISPATCH_TASK"), "number": env("DISPATCH_NUMBER")},
        read(os.path.join(data, "permission.txt")).strip(),
        gate.split_list(env("ALLOWED_USERS")),
        open_prs,
        target=target,
        pattern=gate.plans_pattern(read(os.path.join(data, "AGENTS.md"))),
        default_sha=read(os.path.join(data, "default-sha.txt")).strip(),
    )
    fields = dataclasses.asdict(decision)
    write(args.out, json.dumps(fields, indent=2) + "\n")
    output(**fields)
    return 2 if decision.refusal else 0


def cmd_models(args: argparse.Namespace) -> int:
    meta = read_json(args.meta)
    hub_cfg = read_json(os.path.join(HUB, "config", "models.json"))
    try:
        repo_cfg = read_json(os.path.join(args.data, "agent-hub.json"))
    except ValueError:
        output(refusal="`.agents/agent-hub.json` is not valid JSON.")
        return 2
    caller, dispatch = env("MODELS"), env("DISPATCH_MODEL")
    try:
        model = models.resolve(hub_cfg, repo_cfg, caller, dispatch, meta["role"])
        review_model = models.resolve(hub_cfg, repo_cfg, caller, "", "reviewer")
    except models.ModelError as error:
        output(refusal=f"Model configuration: {report.redact(' '.join(str(error).split()))[:300]}")
        return 2
    web = models.web_allowed(meta["task"], env("ALLOW_WEB") == "true", meta["issue_author_trusted"])
    base = read_json(os.path.join(HUB, "config", "opencode.ci.json"))
    write(args.out, models.build_opencode_config(base, web, meta["plans_pattern"].replace("<slug>", "*")))
    output(model=model, review_model=review_model, web=web)
    return 0


def cmd_context(args: argparse.Namespace) -> int:
    meta = read_json(args.meta)
    issue = read_json(os.path.join(args.data, "issue.json"))
    if env("GITHUB_EVENT_NAME") == "issues":
        # The label approves the text as it was then, not a later edit.
        issue = json.loads(read(env("GITHUB_EVENT_PATH")))["issue"]
    data = {
        **meta,
        "issue": issue,
        "comments": read_list(os.path.join(args.data, "comments.json")),
        "review_comments": read_list(os.path.join(args.data, "review-comments.json")),
        "reviews": read_list(os.path.join(args.data, "reviews.json")),
        "app_client_id": env("APP_CLIENT_ID"),
        "protected": publish.protected_globs(env("PROTECTED_PATHS")),
    }
    write(args.out, context.build_prompt(args.task or meta["task"], data, os.path.join(HUB, "pipeline", "prompts")))
    return 0


def cmd_report(args: argparse.Namespace) -> int:
    """Summarize a run. Runs in the agent job, so its output is untrusted input for later jobs."""
    log = report.redact(read(args.run))
    summary = report.parse_run(log)
    if args.reason:
        summary.errors.append(args.reason)
    elif args.exit_code == 124:
        summary.errors.append("The agent reached its time limit.")
    elif args.exit_code != 0 and not summary.errors:
        summary.errors.append(f"The agent exited with code {args.exit_code}.")
    summary.message = report.redact(summary.message)
    write(args.run, log)
    write(args.out, json.dumps({**dataclasses.asdict(summary), "exit_code": args.exit_code}, indent=2) + "\n")
    return 0


def load_summary(path: str) -> tuple[report.RunSummary, int]:
    data = read_json(path)
    if not isinstance(data, dict):
        return report.RunSummary(errors=["The agent job produced no report; see the run log."]), 1
    exit_code = data.pop("exit_code", 1)
    return report.RunSummary(**data), int(exit_code)


def cmd_comment(args: argparse.Namespace) -> int:
    """Render the run comment and output the result."""
    summary, exit_code = load_summary(args.report)
    task = env("TASK")
    result = env("RESULT") or report.outcome(task, summary, exit_code, env("PLAN_STATUS"))
    fields = {
        "run": env("GITHUB_RUN_ID"),
        "sha": env("HEAD_SHA"),
        "plan": env("PLAN_PATH"),
        "result": result,
        "at": env("SNAPSHOT_AT"),
    }
    notes = read(args.notes) if args.notes else ""
    write(args.out, report.render_comment(summary, task, env("MODEL"), env("RUN_URL"), fields, notes))
    output(result=result)
    return 0


def cmd_verify_bundle(args: argparse.Namespace) -> int:
    globs = publish.protected_globs(env("PROTECTED_PATHS"))
    verified = publish.verify_bundle(args.repo, args.bundle, args.base, args.expected_head, globs, args.only_plan)
    if verified.problems:
        shown = verified.problems[:20]
        more = len(verified.problems) - len(shown)
        lines = ["Nothing was published:", "", *(f"- {problem}" for problem in shown)]
        write(args.notes, "\n".join(lines + ([f"- and {more} more"] if more else [])) + "\n")
        return 2
    output(tip=verified.tip)
    if args.only_plan:
        path = verified.changed[0]
        output(plan_path=path, slug=publish.slug_of(path, args.pattern))
    return 0


def cmd_plan_info(args: argparse.Namespace) -> int:
    text = read(args.file)
    output(plan_status=publish.plan_status(text), title=publish.plan_title(text, "AI plan"))
    return 0


def cmd_checks(args: argparse.Namespace) -> int:
    """Output the state of a commit's checks: none, pending, failed or passed."""
    runs = [run for page in read_json(args.check_runs) or [] for run in page["check_runs"]]
    statuses = [status for page in read_json(args.statuses) or [] for status in page["statuses"]]
    pending, failed, total = publish.summarize_checks(runs, statuses, env("GITHUB_RUN_ID"))
    state = "pending" if pending else "failed" if failed else "passed" if total else "none"
    names = ", ".join(f"`{publish.printable(name)}`" for name in (pending or failed)[:20])
    print(f"{state}\t{names}")
    return 0


def cmd_status_label(args: argparse.Namespace) -> int:
    jobs = {name: job["result"] for name, job in json.loads(env("NEEDS")).items()}
    label = report.status_label(env("TASK"), jobs, env("RESULT"), env("READY") == "true", env("DRAFT") != "false")
    output(label=label)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="pipeline", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)

    def command(name: str, handler: Any, *options: str, optional: tuple[str, ...] = ()) -> argparse.ArgumentParser:
        sub = commands.add_parser(name)
        for option in options:
            sub.add_argument(f"--{option}", required=True)
        for option in optional:
            sub.add_argument(f"--{option}", default="")
        sub.set_defaults(handler=handler)
        return sub

    command("gate", cmd_gate, "data", "out")
    command("models", cmd_models, "data", "meta", "out")
    command("context", cmd_context, "data", "meta", "out", optional=("task",))
    run = command("report", cmd_report, "run", "out", optional=("reason",))
    run.add_argument("--exit-code", type=int, default=0)
    command("comment", cmd_comment, "report", "out", optional=("notes",))
    command(
        "verify-bundle",
        cmd_verify_bundle,
        "repo",
        "bundle",
        "base",
        "expected-head",
        "notes",
        optional=("only-plan", "pattern"),
    )
    command("plan-info", cmd_plan_info, "file")
    command("checks", cmd_checks, "check-runs", "statuses")
    command("status-label", cmd_status_label)
    args = parser.parse_args(argv)
    handler = args.handler
    return int(handler(args))


if __name__ == "__main__":
    sys.exit(main())
