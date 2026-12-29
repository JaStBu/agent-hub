import json
import shutil
from pathlib import Path

import pytest

from pipeline.__main__ import main

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def workdir(tmp_path, monkeypatch):
    data = tmp_path / "data"
    data.mkdir()
    event = json.loads((FIXTURES / "event-issue.json").read_text())
    (tmp_path / "event.json").write_text(json.dumps(event))
    edited = {**event["issue"], "body": "Edited after the label"}
    (data / "issue.json").write_text(json.dumps(edited))
    (data / "permission.txt").write_text("admin\n")
    (data / "default-sha.txt").write_text("dddd\n")
    (data / "open-pulls.json").write_text("[[]]")
    env = {
        "GITHUB_EVENT_NAME": "issues",
        "GITHUB_EVENT_PATH": str(tmp_path / "event.json"),
        "GITHUB_REPOSITORY": "octo/repo",
        "GITHUB_OUTPUT": str(tmp_path / "out.txt"),
        "GITHUB_RUN_ID": "5",
        "ALLOW_WEB": "true",
    }
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    return tmp_path


def outputs(workdir):
    path = workdir / "out.txt"
    return dict(line.split("=", 1) for line in path.read_text().splitlines() if "=" in line)


def gate_args(workdir):
    return ["gate", "--data", str(workdir / "data"), "--out", str(workdir / "meta.json")]


def test_gate_models_context(workdir):
    common = ["--data", str(workdir / "data"), "--meta", str(workdir / "meta.json")]
    assert main(gate_args(workdir)) == 0
    assert main(["models", *common, "--out", str(workdir / "config.json")]) == 0
    assert main(["context", *common, "--out", str(workdir / "prompt.md")]) == 0
    values = outputs(workdir)
    assert values["task"] == "plan" and values["refusal"] == "" and values["web"] == "true"
    assert values["model"].startswith("openrouter/")
    assert json.loads((workdir / "config.json").read_text())["permissions"][-1]["effect"] == "allow"
    prompt = (workdir / "prompt.md").read_text()
    assert "Body at label time" in prompt and "Edited after the label" not in prompt


def test_refusals_exit_with_2(workdir, monkeypatch):
    (workdir / "data" / "permission.txt").write_text("read\n")
    assert main(gate_args(workdir)) == 2
    assert outputs(workdir)["refusal"]
    monkeypatch.setenv("DISPATCH_MODEL", "nope")
    common = ["--data", str(workdir / "data"), "--meta", str(workdir / "meta.json")]
    assert main(["models", *common, "--out", str(workdir / "config.json")]) == 2
    assert "invalid model" in outputs(workdir)["refusal"]


def test_report_and_comment(workdir, monkeypatch):
    run = workdir / "run.jsonl"
    shutil.copy(FIXTURES / "run.jsonl", run)
    report = workdir / "report.json"
    comment = workdir / "comment.md"
    assert main(["report", "--run", str(run), "--exit-code", "124", "--out", str(report)]) == 0
    monkeypatch.setenv("TASK", "implement")
    assert main(["comment", "--report", str(report), "--out", str(comment)]) == 0
    assert outputs(workdir)["result"] == "failed"
    assert "time limit" in comment.read_text()
    assert main(["comment", "--report", str(workdir / "missing.json"), "--out", str(comment)]) == 0
    assert "no report" in comment.read_text()


def test_checks_reads_paginated_api_output(workdir, capsys):
    run = {"name": "t", "status": "completed", "conclusion": "failure", "details_url": ""}
    (workdir / "runs.json").write_text(json.dumps([{"check_runs": [run]}, {"check_runs": []}]))
    (workdir / "statuses.json").write_text(json.dumps([{"statuses": []}]))
    args = ["checks", "--check-runs", str(workdir / "runs.json"), "--statuses", str(workdir / "statuses.json")]
    assert main(args) == 0
    assert capsys.readouterr().out == "failed\t`t`\n"
