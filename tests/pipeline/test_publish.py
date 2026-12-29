import subprocess

import pytest

from pipeline import publish

GLOBS = publish.protected_globs("")
PATTERN = "docs/plans/<slug>.md"
FAKE_KEY = "sk-or-" + "v1-" + "a1b2" * 10


def git(repo, *args):
    result = subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True)
    return result.stdout.strip()


def commit(repo, files, message="change"):
    for name, text in files.items():
        path = repo / name
        if text is None:
            path.unlink()
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", message)
    return git(repo, "rev-parse", "HEAD")


@pytest.fixture
def repos(tmp_path):
    """The agent's clone, the publisher's clone and their common base commit."""
    agent = tmp_path / "agent"
    agent.mkdir()
    git(agent, "init", "-q", "-b", "main")
    git(agent, "config", "user.name", "t")
    git(agent, "config", "user.email", "t@example.com")
    commit(agent, {"a.txt": "0\n"})
    base = commit(agent, {"a.txt": "1\n", ".github/workflows/ci.yml": "on: push\n"})
    git(tmp_path, "clone", "-q", str(agent), "publisher")
    return agent, tmp_path / "publisher", base


def bundle(agent, base, ref=publish.BUNDLE_REF):
    path = agent.parent / "agent.bundle"
    git(agent, "update-ref", ref, "HEAD")
    git(agent, "bundle", "create", "-q", str(path), f"{base}..{ref}")
    return str(path)


def verify(repos, path, expected_head=None, only_plan=""):
    _, publisher, base = repos
    return publish.verify_bundle(str(publisher), path, base, expected_head or base, GLOBS, only_plan)


@pytest.mark.parametrize(
    ("path", "protected"),
    [
        (".github/workflows/x.yml", True),
        (".github/CODEOWNERS", True),
        (".GitHub/workflows/x.yml", True),
        (".github", True),
        (".agents", True),
        ("opencode.json", True),
        ("opencode.jsonc", True),
        (".opencode/agents/planner.md", True),
        (".agents/agent-hub.json", True),
        ("tools.json", True),
        ("docs/a.md", False),
        ("docs/tools.json", False),
        ("sub/.github/workflows/x.yml", False),
        (".agents/docs/skills/plan-feature.md", False),
    ],
)
def test_protected_paths(path, protected):
    assert bool(publish.check_changes([path], GLOBS)) is protected


def test_extra_globs_only_add():
    globs = publish.protected_globs("infra/**, **/secrets.*\n*.lock")
    for path in ("infra/a/b.tf", "x/y/secrets.env", "secrets.env", "uv.lock", "tools.json"):
        assert publish.check_changes([path], globs), path
    assert not publish.check_changes(["a/uv.lock", "infrastructure.md"], globs)


def test_too_many_files():
    assert publish.check_changes([f"f{i}" for i in range(200)], []) == []
    assert "too many" in publish.check_changes([f"f{i}" for i in range(201)], [])[0]


def test_fast_forward_ok(repos):
    agent, publisher, base = repos
    tip = commit(agent, {"b.txt": "1\n"})
    verified = verify(repos, bundle(agent, base))
    assert (verified.tip, verified.changed, verified.problems) == (tip, ["b.txt"], [])
    assert git(publisher, "rev-parse", publish.BUNDLE_REF) == tip


def test_moved_remote_head_is_refused(repos):
    agent, _, base = repos
    commit(agent, {"b.txt": "1\n"})
    assert "changed while" in verify(repos, bundle(agent, base), expected_head="f" * 40).problems[0]


def test_non_fast_forward_is_refused(repos):
    agent, _, base = repos
    parent = git(agent, "rev-parse", f"{base}^")
    git(agent, "checkout", "-q", "-b", "rewrite", parent)
    commit(agent, {"b.txt": "1\n"})
    assert "does not descend" in verify(repos, bundle(agent, parent)).problems[0]


def test_garbage_and_foreign_refs_are_refused(repos, tmp_path):
    agent, _, base = repos
    garbage = tmp_path / "garbage"
    garbage.write_text("no bundle")
    assert "invalid" in verify(repos, str(garbage)).problems[0]
    commit(agent, {"b.txt": "1\n"})
    assert "unexpected refs" in verify(repos, bundle(agent, base, "refs/heads/evil")).problems[0]


@pytest.mark.parametrize(
    "files",
    [
        {".github/workflows/new.yml": "on: push\n"},
        {".github/workflows/ci.yml": None},
        {".github/workflows/ci.yml": None, "docs/ci.yml": "on: push\n"},
    ],
)
def test_protected_path_is_refused(repos, files):
    agent, _, base = repos
    commit(agent, {**files, "ok.txt": "1\n"})
    problems = verify(repos, bundle(agent, base)).problems
    assert len(problems) == 1 and "protected path: `.github/workflows/" in problems[0]


def test_plan_task_may_only_change_the_plan(repos):
    agent, _, base = repos
    commit(agent, {"docs/plans/version-flag.md": "# T\n"})
    verified = verify(repos, bundle(agent, base), only_plan=PATTERN)
    assert verified.problems == []
    assert publish.slug_of(verified.changed[0], PATTERN) == "version-flag"
    assert "only the plan file" in verify(repos, bundle(agent, base), only_plan="docs/plans/other.md").problems[0]
    commit(agent, {"docs/plans/second.md": "# T\n"})
    assert "exactly one" in verify(repos, bundle(agent, base), only_plan=PATTERN).problems[0]


def test_leaked_key_is_refused_even_if_removed_later(repos):
    agent, _, base = repos
    commit(agent, {"b.txt": FAKE_KEY + "\n"})
    commit(agent, {"b.txt": "clean\n"})
    assert "API key" in verify(repos, bundle(agent, base)).problems[0]


@pytest.mark.parametrize(
    ("path", "slug"),
    [
        ("docs/plans/a-b.md", "a-b"),
        ("docs/plans/A.md", ""),
        ("docs/plans/x/a.md", ""),
        ("docs/plans/" + "a" * 61 + ".md", ""),
    ],
)
def test_slug_of(path, slug):
    assert publish.slug_of(path, PATTERN) == slug


def test_plan_header():
    text = "# Version  flag\n\nStatus: ready\nSource: x\n\n## Goal\n\nStatus: needs-input\n"
    assert publish.plan_status(text) == "ready"
    assert publish.plan_title(text, "x") == "Version flag"
    assert publish.plan_status("# T\n\n**Status:** `needs-input`\n") == "needs-input"
    assert publish.plan_status("# T\n\nStatus: bogus\n") == ""
    assert publish.plan_status("# T\n\n## Goal\n\nStatus: ready\n") == ""
    assert publish.plan_title("no heading", "fallback") == "fallback"


def test_summarize_checks():
    def run(name, status, conclusion=None, run_id=1):
        url = f"https://github.com/o/r/actions/runs/{run_id}/job/2"
        return {"name": name, "status": status, "conclusion": conclusion, "details_url": url}

    runs = [
        run("test", "completed", "success"),
        run("skipped", "completed", "skipped"),
        run("cancelled", "completed", "cancelled"),
        run("lint", "in_progress"),
        run("agent / finalize", "in_progress", run_id=99),
    ]
    statuses = [{"context": "ext", "state": "failure"}, {"context": "slow", "state": "pending"}]
    assert publish.summarize_checks(runs, statuses, "99") == (["lint", "slow"], ["cancelled", "ext"], 6)
    assert publish.summarize_checks([runs[-1]], [], "99") == ([], [], 0)
    earlier = run("agent / agent", "completed", "failure", run_id=50)
    assert publish.summarize_checks([runs[-1], earlier], [], "99") == ([], [], 0)
    assert publish.summarize_checks([earlier], [], "99") == ([], ["agent / agent"], 1)
