import importlib.util
import json
import os
from pathlib import Path

import pytest

CHECKER = Path(__file__).resolve().parent.parent / "skills" / "docs-audit" / "scripts" / "check_agent_setup.py"
spec = importlib.util.spec_from_file_location("check_agent_setup", CHECKER)
if spec is None or spec.loader is None:
    raise ImportError(f"Cannot load checker from {CHECKER}")
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)

CONTEXT = "## Repository context\n\n1. Read the entry file.\n"


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def skill_md(name: str, description: str = "Does a thing.", body: str = CONTEXT, extra: str = "") -> str:
    return f"---\nname: {name}\ndescription: {description}\n{extra}---\n\n# {name}\n\n{body}"


def make_skill(root: Path, name: str, **kwargs) -> Path:
    path = root / "skills" / name / "SKILL.md"
    write(path, skill_md(name, **kwargs))
    return path


@pytest.fixture
def hub(tmp_path):
    make_skill(tmp_path, "alpha")
    make_skill(tmp_path, "beta")
    write(
        tmp_path / "instructions" / "x.instructions.md",
        '---\napplyTo: "**"\n---\n\n- one\n- two\n',
    )
    write(
        tmp_path / "agents" / "copilot" / "p.agent.md",
        "---\nname: p\ndescription: d\n---\nbody\n",
    )
    return tmp_path


def run_hub(root):
    findings = checker.Findings()
    checker.check_hub(str(root), findings)
    return findings


def run_repo(root, hub_skills):
    findings = checker.Findings()
    checker.check_repo(str(root), str(hub_skills), findings)
    return findings


def messages(findings, level="ERROR"):
    return [path + ": " + msg for lvl, path, msg in findings.items if lvl == level]


def test_valid_hub(hub):
    findings = run_hub(hub)
    assert findings.items == []


def test_name_folder_mismatch(hub):
    write(hub / "skills" / "alpha" / "SKILL.md", skill_md("gamma"))
    assert any("does not equal folder name" in m for m in messages(run_hub(hub)))


def test_description_too_long(hub):
    make_skill(hub, "alpha", description="x" * 401)
    assert any("description has 401" in m for m in messages(run_hub(hub)))


def test_total_budget_overflow(hub):
    for index in range(10):
        make_skill(hub, f"s{index}", description="x" * 390)
    assert any("descriptions total" in m for m in messages(run_hub(hub)))


def test_missing_context_block(hub):
    make_skill(hub, "alpha", body="Nothing here.\n")
    assert any("Repository context" in m for m in messages(run_hub(hub)))


def test_body_too_long(hub):
    make_skill(hub, "alpha", body=CONTEXT + "line\n" * 500)
    assert any("body has" in m for m in messages(run_hub(hub)))


def test_escaping_link(hub):
    write(hub / "skills" / "beta" / "other.md", "x\n")
    make_skill(hub, "alpha", body=CONTEXT + "See [b](../beta/other.md).\n")
    assert any("leaves the skill folder" in m for m in messages(run_hub(hub)))


def test_broken_link_and_ignored_links(hub):
    body = CONTEXT + "[a](missing.md) [b](https://x.y/z) [c](#anchor) `[d](nope.md)`\n"
    make_skill(hub, "alpha", body=body)
    errors = messages(run_hub(hub))
    assert len(errors) == 1 and "missing.md" in errors[0]


def test_absolute_path(hub):
    forbidden = "/" + "Users/someone/x"
    make_skill(hub, "alpha", body=CONTEXT + f"Path {forbidden} here.\n")
    assert any("absolute user path" in m for m in messages(run_hub(hub)))


def test_vendored_without_notice(hub):
    make_skill(hub, "alpha", extra='metadata:\n  upstream: "org/repo@abc skills/alpha v1"\n')
    assert any("THIRD_PARTY_NOTICES.md" in m for m in messages(run_hub(hub)))
    write(hub / "THIRD_PARTY_NOTICES.md", "- alpha\n")
    assert run_hub(hub).items == []


def test_instruction_and_agent_checks(hub):
    write(hub / "instructions" / "x.instructions.md", "---\nname: x\n---\n" + "- l\n" * 26)
    write(hub / "agents" / "copilot" / "p.agent.md", "---\nname: p\n---\n")
    errors = messages(run_hub(hub))
    assert any("applyTo" in m for m in errors)
    assert any("non-empty lines" in m for m in errors)
    assert any("description is missing" in m for m in errors)


def write_json(path: Path, data) -> None:
    write(path, data if isinstance(data, str) else json.dumps(data))


MODELS = {
    "roles": {
        role: {"model": "openrouter/a/b#high"} for role in ("planner", "implementer", "reviewer", "lessons")
    }
}
LABEL = {"name": "ai:plan", "color": "1d76db", "description": "Plan"}


def test_valid_pipeline_config(hub):
    write(hub / "agents" / "opencode" / "planner.md", "---\ndescription: d\nmode: primary\n---\nbody\n")
    write_json(hub / "config" / "models.json", MODELS)
    write_json(hub / "config" / "opencode.ci.json", {"share": "disabled"})
    write_json(hub / "config" / "labels.json", [LABEL])
    assert run_hub(hub).items == []


def test_opencode_agent_frontmatter(hub):
    write(hub / "agents" / "opencode" / "planner.md", "---\nname: planner\n---\nbody\n")
    errors = messages(run_hub(hub))
    assert "agents/opencode/planner.md: frontmatter: description is missing" in errors
    assert "agents/opencode/planner.md: frontmatter: mode is missing" in errors


@pytest.mark.parametrize(
    ("roles", "expected"),
    [
        ({k: v for k, v in MODELS["roles"].items() if k != "lessons"}, "role 'lessons' is missing"),
        (dict(MODELS["roles"], tester={"model": "openrouter/a/b"}), "unknown role 'tester'"),
        (dict(MODELS["roles"], planner={"model": "anthropic/claude"}), "role 'planner': invalid model"),
    ],
)
def test_models_config_errors(hub, roles, expected):
    write_json(hub / "config" / "models.json", {"roles": roles})
    errors = messages(run_hub(hub))
    assert len(errors) == 1 and expected in errors[0]


def test_invalid_ci_config_json(hub):
    write_json(hub / "config" / "opencode.ci.json", "{// comment\n}")
    assert any("config/opencode.ci.json: invalid JSON" in m for m in messages(run_hub(hub)))


def test_label_config_errors(hub):
    write_json(hub / "config" / "labels.json", [{"name": "plan", "color": "#fff"}])
    errors = messages(run_hub(hub))
    assert any("must start with 'ai:'" in m for m in errors)
    assert any("6 hex digits" in m for m in errors)
    assert any("description is missing" in m for m in errors)


def test_frontmatter_block_scalar_and_quotes():
    text = "---\nname: 'a'\ndescription: >\n  one\n  two\nmetadata:\n  upstream: \"u v1\"\n---\nbody"
    front, body = checker.parse_frontmatter(text)
    assert front["name"] == "a"
    assert front["description"] == "one two"
    assert front["metadata"] == {"upstream": "u v1"}
    assert body == "body"


def make_repo(root: Path) -> Path:
    write(
        root / "AGENTS.md",
        "# Repo\n\n## Agent profile\n\n- Checks: `none`\n- Plans: `docs/plans/<slug>.md`\n\nSee [docs](docs/a.md).\n",
    )
    write(root / "docs" / "a.md", "x\n")
    return root


@pytest.fixture
def hub_skills(hub):
    return hub / "skills"


def test_valid_repo(tmp_path, hub_skills):
    repo = make_repo(tmp_path / "repo")
    write(
        repo / ".agents" / "skills" / "local" / "SKILL.md",
        skill_md("local", body="No block needed.\n"),
    )
    write(repo / ".agents" / "docs" / "skills" / "alpha.md", "ext\n")
    assert run_repo(repo, hub_skills).items == []


def test_repo_skill_may_link_outside_its_folder(tmp_path, hub_skills):
    repo = make_repo(tmp_path / "repo")
    body = "See [rules](../../../AGENTS.md).\n"
    write(repo / ".agents" / "skills" / "local" / "SKILL.md", skill_md("local", body=body))
    assert run_repo(repo, hub_skills).items == []


def test_missing_agents_md(tmp_path, hub_skills):
    repo = tmp_path / "repo"
    repo.mkdir()
    assert any("AGENTS.md: missing" in m for m in messages(run_repo(repo, hub_skills)))


def test_missing_profile(tmp_path, hub_skills):
    repo = tmp_path / "repo"
    write(repo / "AGENTS.md", "# Repo\n")
    assert any("Agent profile" in m for m in messages(run_repo(repo, hub_skills)))


def test_profile_without_plans(tmp_path, hub_skills):
    repo = tmp_path / "repo"
    write(repo / "AGENTS.md", "# Repo\n\n## Agent profile\n\n- Checks: none\n")
    assert any("'Plans'" in m for m in messages(run_repo(repo, hub_skills)))


def test_name_collision(tmp_path, hub_skills):
    repo = make_repo(tmp_path / "repo")
    write(repo / ".agents" / "skills" / "alpha" / "SKILL.md", skill_md("alpha"))
    assert any("collides with hub skill" in m for m in messages(run_repo(repo, hub_skills)))


def test_agents_md_length(tmp_path, hub_skills):
    repo = make_repo(tmp_path / "repo")
    base = (repo / "AGENTS.md").read_text()
    write(repo / "AGENTS.md", base + "line\n" * 40)
    findings = run_repo(repo, hub_skills)
    assert messages(findings) == [] and any("AGENTS.md" in m for m in messages(findings, "WARN"))
    write(repo / "AGENTS.md", base + "line\n" * 60)
    assert any("max 60" in m for m in messages(run_repo(repo, hub_skills)))


def test_unknown_extension_and_prompt_files(tmp_path, hub_skills):
    repo = make_repo(tmp_path / "repo")
    write(repo / ".agents" / "docs" / "skills" / "nope.md", "x\n")
    write(repo / ".github" / "prompts" / "p.prompt.md", "x\n")
    warnings = messages(run_repo(repo, hub_skills), "WARN")
    assert len(warnings) == 2


def test_cli_exit_codes(hub, tmp_path, capsys):
    assert checker.run(["--hub", str(hub)]) == 0
    make_skill(hub, "alpha", body="none\n")
    assert checker.run(["--hub", str(hub)]) == 1
    assert "ERROR" in capsys.readouterr().out
    repo = make_repo(tmp_path / "repo")
    assert checker.run(["--repo", str(repo), "--hub-skills", str(hub / "skills")]) == 0


def test_default_hub_skills_is_checker_skills_folder():
    assert os.path.realpath(checker.default_hub_skills()) == str(CHECKER.parent.parent.parent.resolve())
