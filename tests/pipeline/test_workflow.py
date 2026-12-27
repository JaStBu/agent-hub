"""Security invariants of the reusable workflow (ADR-0005), checked on its text."""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = (ROOT / ".github" / "workflows" / "agent.yml").read_text(encoding="utf-8")
TEMPLATE = (ROOT / "templates" / "workflows" / "agent.yml").read_text(encoding="utf-8")
JOB_RE = re.compile(r"^  ([a-z-]+):\n((?:    .*\n|\n)+)", re.MULTILINE)
ANCHOR_RE = re.compile(r"^      - &([a-z-]+)\n((?:        .*\n|\n)+)", re.MULTILINE)


def jobs():
    text = WORKFLOW.split("\njobs:\n", 1)[1]
    anchors = dict(ANCHOR_RE.findall(text))
    expanded = {}
    for name, body in JOB_RE.findall(text):
        for anchor, step in anchors.items():
            body = body.replace(f"      - *{anchor}\n", f"      -\n{step}")
        expanded[name] = body
    return expanded


JOBS = jobs()


def test_all_jobs_are_parsed():
    expected = {"gate", "start", "agent", "publish", "review", "finalize", "setup-labels", "cleanup"}
    assert set(JOBS) == expected
    assert "OPENROUTER_API_KEY" in JOBS["review"] and "persist-credentials" in JOBS["publish"]


@pytest.mark.parametrize("name", ["agent", "review"])
def test_agent_jobs_hold_no_write_access(name):
    job = JOBS[name]
    assert "    permissions:\n      contents: read\n    " in job
    assert "write" not in re.sub(r"write-report|Write the report", "", job)
    for forbidden in ("create-github-app-token", "AGENT_APP_PRIVATE_KEY", "github.token", "GH_TOKEN"):
        assert forbidden not in job
    checkouts = job.count("uses: actions/checkout@")
    assert checkouts == 2
    assert job.count("persist-credentials: false") == checkouts


def test_only_agent_jobs_see_the_model_key():
    for name, job in JOBS.items():
        assert ("secrets.OPENROUTER_API_KEY" in job) is (name in ("agent", "review")), name


def test_jobs_with_a_write_token_run_no_agent():
    for name, job in JOBS.items():
        if "create-github-app-token" in job:
            assert "opencode run" not in job and "inputs.setup " not in job, name


def test_gate_is_read_only():
    assert "write" not in JOBS["gate"] and "AGENT_APP_PRIVATE_KEY" not in JOBS["gate"]


def test_scripts_contain_no_expressions():
    lines = WORKFLOW.splitlines()
    for index, line in enumerate(lines):
        match = re.match(r"( *)(?:- )?run: (.*)", line)
        if not match:
            continue
        assert "${{" not in line
        if not match.group(2).rstrip().endswith("|"):
            continue
        for body in lines[index + 1 :]:
            if body.strip() and len(body) - len(body.lstrip()) <= len(match.group(1)):
                break
            assert "${{" not in body, body


def test_actions_are_pinned():
    for uses in re.findall(r"^ +(?:- )?uses: (.+)", WORKFLOW, re.MULTILINE):
        assert re.fullmatch(r"[\w./-]+@[0-9a-f]{40} # v\S+", uses), uses


def test_no_pull_request_target():
    assert "pull_request_target" not in WORKFLOW + TEMPLATE


def test_template_filters_trigger_labels():
    assert "write" not in TEMPLATE
    for label in ("ai:plan", "ai:replan", "ai:implement", "ai:lessons"):
        assert f'"{label}"' in TEMPLATE
    assert '"ai:running"' not in TEMPLATE
