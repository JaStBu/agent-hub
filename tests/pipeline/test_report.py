from pathlib import Path

import pytest

from pipeline import report

RUN = (Path(__file__).parent / "fixtures" / "run.jsonl").read_text(encoding="utf-8")
FAKE_KEY = "sk-or-" + "v1-" + "a1b2" * 10


def test_parse_run():
    summary = report.parse_run(RUN)
    assert summary.message == "## Final report\n\nAll phases done.\n\n**Result: complete**"
    assert summary.cost == pytest.approx(0.015)
    assert summary.tokens == {"input": 1200, "output": 70, "reasoning": 10, "cache_read": 5, "cache_write": 7}
    assert summary.errors == []
    assert summary.trailers == {"Result": "complete"}


def test_parse_run_error_event():
    summary = report.parse_run('{"type":"error","error":{"type":"unknown","message":"Model not found"}}\n')
    assert summary.errors == ["Model not found"]
    assert report.outcome("implement", summary, 1) == "failed"


@pytest.mark.parametrize(
    ("message", "expected"),
    [
        ("Verdict: pass", {"Verdict": "pass"}),
        ("- `Verdict: blockers`.", {"Verdict": "blockers"}),
        ("**Status:** ready", {"Status": "ready"}),
        ("Verdict: pass\ntext\nVerdict: blockers", {"Verdict": "blockers"}),
        ("Verdict: pass | blockers", {}),
        ("The Verdict: pass is wrong", {}),
        ("Result: great", {}),
    ],
)
def test_trailers(message, expected):
    assert report.parse_trailers(message) == expected


@pytest.mark.parametrize(
    ("task", "message", "exit_code", "plan", "expected"),
    [
        ("plan", "Status: ready", 0, "needs-input", "needs-input"),
        ("plan", "Status: ready", 0, "", "failed"),
        ("implement", "Result: complete", 0, "", "complete"),
        ("implement", "no trailer", 0, "", "blocked"),
        ("implement", "Result: complete", 124, "", "failed"),
        ("review", "Verdict: pass", 0, "", "pass"),
        ("review", "no trailer", 0, "", "failed"),
        ("lessons", "None.", 0, "", "done"),
        ("lessons", "", 0, "", "failed"),
    ],
)
def test_outcome(task, message, exit_code, plan, expected):
    summary = report.RunSummary(message=message, trailers=report.parse_trailers(message))
    assert report.outcome(task, summary, exit_code, plan) == expected


def test_render_comment():
    fields = {"run": "5", "sha": "abc", "plan": "docs/plans/x.md", "result": "complete", "at": "2026-12-02T10:00:00Z"}
    body = report.render_comment(report.parse_run(RUN), "implement", "openrouter/a/b", "https://x/runs/5", fields)
    assert report.parse_marker(body) == {**fields, "task": "implement"}
    assert "`openrouter/a/b`" in body and "$0.0150" in body and "https://x/runs/5" in body
    assert "All phases done." in body
    assert "(1212 in, 70 out)" in body


def test_comment_is_bounded_and_redacted():
    summary = report.RunSummary(message=f"key {FAKE_KEY} " + "x" * 70000)
    body = report.render_comment(summary, "review", "m", "u", {"result": "pass"})
    assert len(body) < 65536
    assert "[truncated:" in body
    assert FAKE_KEY not in body and "[redacted]" in body


def test_marker_must_start_the_comment_and_cannot_be_broken_out_of():
    marker = report.render_marker({"task": "plan", "plan": "a --> b result=x"})
    assert report.parse_marker("text\n" + marker) == {}
    assert report.parse_marker(marker)["plan"] == "a--bresult=x"


@pytest.mark.parametrize(
    ("task", "jobs", "result", "ready", "draft", "expected"),
    [
        ("plan", {}, "ready", False, True, ""),
        ("plan", {}, "ready", False, False, "ai:blocked"),
        ("replan", {}, "needs-input", False, True, "ai:needs-input"),
        ("implement", {}, "complete", True, True, ""),
        ("implement", {}, "complete", False, True, "ai:blocked"),
        ("implement", {}, "blocked", False, True, "ai:blocked"),
        ("implement", {}, "refused", False, True, "ai:blocked"),
        ("implement", {"agent": "failure"}, "", False, True, "ai:failed"),
        ("lessons", {"agent": "success", "review": "skipped"}, "done", False, True, ""),
        ("plan", {}, "failed", False, True, "ai:failed"),
    ],
)
def test_status_label(task, jobs, result, ready, draft, expected):
    assert report.status_label(task, jobs, result, ready, draft) == expected
