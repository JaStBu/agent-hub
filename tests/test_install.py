import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "install.sh"


def write(path: Path, text: str = "x\n") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


@pytest.fixture
def hub(tmp_path):
    root = tmp_path / "hub"
    (root / "scripts").mkdir(parents=True)
    shutil.copy(SCRIPT, root / "scripts" / "install.sh")
    for name in ("alpha", "beta"):
        write(root / "skills" / name / "SKILL.md")
    write(root / "instructions" / "agent-hub.instructions.md")
    write(root / "agents" / "copilot" / "planner.agent.md")
    write(root / "agents" / "opencode" / "planner.md")
    return root.resolve()


@pytest.fixture
def home(tmp_path):
    path = tmp_path / "home"
    path.mkdir()
    return path


def run(hub, home, *args):
    env = dict(os.environ, HOME=str(home))
    return subprocess.run(
        ["bash", str(hub / "scripts" / "install.sh"), *args],
        env=env,
        check=False,
        capture_output=True,
        text=True,
    )


def counts(result):
    match = re.search(r"ok=(\d+) changed=(\d+) removed=(\d+) skipped=(\d+)", result.stdout)
    assert match, result.stdout
    return dict(zip(("ok", "changed", "removed", "skipped"), map(int, match.groups()), strict=True))


def snapshot(home):
    return sorted((str(p.relative_to(home)), os.readlink(p) if p.is_symlink() else "") for p in home.rglob("*"))


EXPECTED_LINKS = {
    ".agents/skills/alpha": "skills/alpha",
    ".agents/skills/beta": "skills/beta",
    ".copilot/instructions/agent-hub.instructions.md": "instructions/agent-hub.instructions.md",
    ".copilot/agents/planner.agent.md": "agents/copilot/planner.agent.md",
    ".config/opencode/AGENTS.md": "instructions/agent-hub.instructions.md",
    ".config/opencode/agents/planner.md": "agents/opencode/planner.md",
}


def test_fresh_install(hub, home):
    result = run(hub, home)
    assert result.returncode == 0, result.stderr
    assert counts(result) == {"ok": 0, "changed": 6, "removed": 0, "skipped": 0}
    for link, source in EXPECTED_LINKS.items():
        path = home / link
        assert path.is_symlink()
        assert os.readlink(path) == str(hub / source)
    assert not (home / ".copilot" / "skills").exists()


def test_idempotent(hub, home):
    run(hub, home)
    before = snapshot(home)
    result = run(hub, home)
    assert counts(result) == {"ok": 6, "changed": 0, "removed": 0, "skipped": 0}
    assert snapshot(home) == before


def test_copilot_skills_target(hub, home):
    result = run(hub, home, "--targets", "copilot-skills")
    assert counts(result)["changed"] == 2
    assert (home / ".copilot" / "skills" / "alpha").is_symlink()
    assert not (home / ".agents").exists()


def test_foreign_file_untouched(hub, home):
    write(home / ".config" / "opencode" / "AGENTS.md", "mine\n")
    result = run(hub, home)
    assert result.returncode == 0
    assert "SKIP (foreign)" in result.stdout
    assert counts(result)["skipped"] == 1
    assert (home / ".config" / "opencode" / "AGENTS.md").read_text() == "mine\n"
    assert not (home / ".config" / "opencode" / "AGENTS.md").is_symlink()


def test_foreign_symlink_untouched(hub, home, tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    (home / ".agents" / "skills").mkdir(parents=True)
    (home / ".agents" / "skills" / "alpha").symlink_to(outside)
    result = run(hub, home)
    assert result.returncode == 0
    assert counts(result)["skipped"] == 1
    assert os.readlink(home / ".agents" / "skills" / "alpha") == str(outside)
    assert run(hub, home, "--uninstall").returncode == 0
    assert (home / ".agents" / "skills" / "alpha").is_symlink()


def test_own_link_with_wrong_target_is_replaced(hub, home):
    (home / ".agents" / "skills").mkdir(parents=True)
    (home / ".agents" / "skills" / "alpha").symlink_to(hub / "skills" / "beta")
    result = run(hub, home)
    assert counts(result)["changed"] == 6
    assert os.readlink(home / ".agents" / "skills" / "alpha") == str(hub / "skills" / "alpha")


def test_stale_own_link_is_pruned(hub, home):
    run(hub, home)
    shutil.rmtree(hub / "skills" / "beta")
    result = run(hub, home)
    assert counts(result) == {"ok": 5, "changed": 0, "removed": 1, "skipped": 0}
    assert not (home / ".agents" / "skills" / "beta").is_symlink()
    assert (home / ".agents" / "skills" / "alpha").is_symlink()


def test_stale_opencode_agent_link_is_pruned(hub, home):
    run(hub, home, "--targets", "opencode")
    (hub / "agents" / "opencode" / "planner.md").unlink()
    result = run(hub, home, "--targets", "opencode")
    assert counts(result) == {"ok": 1, "changed": 0, "removed": 1, "skipped": 0}
    assert not (home / ".config" / "opencode" / "agents" / "planner.md").is_symlink()


def test_uninstall_removes_only_own_links(hub, home):
    write(home / ".agents" / "skills" / "other" / "SKILL.md")
    run(hub, home)
    result = run(hub, home, "--uninstall")
    assert counts(result)["removed"] == 6
    remaining = [p for p in home.rglob("*") if p.is_symlink()]
    assert remaining == []
    assert (home / ".agents" / "skills" / "other" / "SKILL.md").exists()


def test_dry_run_changes_nothing(hub, home):
    result = run(hub, home, "--dry-run")
    assert result.returncode == 0
    assert "link" in result.stdout and "dry run" in result.stdout
    assert list(home.iterdir()) == []
    run(hub, home)
    before = snapshot(home)
    run(hub, home, "--dry-run", "--uninstall")
    assert snapshot(home) == before


def test_unknown_target_fails(hub, home):
    result = run(hub, home, "--targets", "agents,bogus")
    assert result.returncode != 0
    assert "unknown target" in result.stderr
    assert list(home.iterdir()) == []


def test_unknown_option_fails(hub, home):
    assert run(hub, home, "--nope").returncode != 0
