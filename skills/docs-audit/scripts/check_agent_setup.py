#!/usr/bin/env python3
"""Mechanical checker for the agent-hub layer model.

Modes:
  --hub PATH    check the hub repository itself (skills, agents, instructions, templates)
  --repo PATH   check a consuming repository (AGENTS.md, profile, repo skills, extensions)

Output: one line per finding (``ERROR|WARN <path>: <message>``) and a summary.
Exit code 1 if there is any ERROR. Standard library only; Python 3.9+.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys

MAX_DESCRIPTION = 400
MAX_TOTAL_DESCRIPTIONS = 3500
MAX_SKILL_LINES = 500
MAX_INSTRUCTION_LINES = 25
WARN_AGENTS_LINES = 40
MAX_AGENTS_LINES = 60
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
CONTEXT_HEADING = "## Repository context"
REPO_SKILL_DIRS = (
    ".agents/skills",
    ".github/skills",
    ".claude/skills",
    ".opencode/skills",
)
# Built from parts so this file does not trip its own check.
FORBIDDEN_PATHS = ("/" + "Users/", "/" + "home/")
LINK_RE = re.compile(r"\[[^\]]*\]\(\s*(<[^>]*>|[^)\s]+)(?:\s+\"[^\"]*\")?\s*\)")
BLOCK_SCALARS = (">", "|", ">-", "|-", ">+", "|+")
PIPELINE_ROLES = {"planner", "implementer", "reviewer", "lessons"}
# Keep in sync with pipeline/models.py.
MODEL_RE = re.compile(r"openrouter/[a-z0-9._-]+/[a-z0-9._:-]+(#[a-z0-9_-]+)?")
LABEL_COLOR_RE = re.compile(r"[0-9a-fA-F]{6}")


class Findings:
    def __init__(self) -> None:
        self.items: list[tuple[str, str, str]] = []

    def error(self, path: str, msg: str) -> None:
        self.items.append(("ERROR", path, msg))

    def warn(self, path: str, msg: str) -> None:
        self.items.append(("WARN", path, msg))

    @property
    def errors(self) -> int:
        return sum(1 for level, _, _ in self.items if level == "ERROR")

    @property
    def warnings(self) -> int:
        return sum(1 for level, _, _ in self.items if level == "WARN")


def read_text(path: str) -> str:
    with open(path, encoding="utf-8", errors="replace") as handle:
        return handle.read()


def unquote(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    return value


def parse_frontmatter(text: str) -> tuple[dict[str, object] | None, str]:
    """Return (frontmatter, body). Frontmatter is None if absent.

    Supports ``key: value``, quoted strings, block scalars and one level of
    nested mappings (``metadata:``).
    """
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return None, text
    end = None
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            end = index
            break
    if end is None:
        return None, text
    data: dict[str, object] = {}
    index = 1
    while index < end:
        line = lines[index]
        index += 1
        if not line.strip() or line.lstrip().startswith("#") or line[0] in " \t":
            continue
        key, sep, value = line.partition(":")
        if not sep:
            continue
        key = key.strip()
        value = value.strip()
        if value in BLOCK_SCALARS:
            parts: list[str] = []
            while index < end and (
                not lines[index].strip() or lines[index][0] in " \t"
            ):
                parts.append(lines[index].strip())
                index += 1
            joiner = "\n" if value.startswith("|") else " "
            data[key] = joiner.join(part for part in parts if part).strip()
        elif value == "":
            nested: dict[str, str] = {}
            while index < end and (
                not lines[index].strip() or lines[index][0] in " \t"
            ):
                sub_key, sub_sep, sub_value = lines[index].partition(":")
                if sub_sep and sub_key.strip():
                    nested[sub_key.strip()] = unquote(sub_value)
                index += 1
            data[key] = nested if nested else ""
        else:
            data[key] = unquote(value)
    return data, "\n".join(lines[end + 1 :])


def strip_code(text: str) -> str:
    """Remove fenced and inline code so examples are not checked as links."""
    out: list[str] = []
    fence: str | None = None
    for line in text.split("\n"):
        stripped = line.lstrip()
        marker = stripped[:3]
        if fence is None and marker in ("```", "~~~"):
            fence = marker
            continue
        if fence is not None:
            if marker == fence:
                fence = None
            continue
        out.append(re.sub(r"`[^`]*`", "", line))
    return "\n".join(out)


def iter_links(text: str) -> list[str]:
    links = []
    for match in LINK_RE.finditer(strip_code(text)):
        target = match.group(1)
        if target.startswith("<") and target.endswith(">"):
            target = target[1:-1]
        links.append(target)
    return links


def is_inside(path: str, folder: str) -> bool:
    path = os.path.realpath(path)
    folder = os.path.realpath(folder)
    return path == folder or path.startswith(folder + os.sep)


def check_links(
    md_path: str,
    rel: str,
    findings: Findings,
    confine_to: str | None = None,
) -> None:
    base = os.path.dirname(md_path)
    for target in iter_links(read_text(md_path)):
        if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", target) or target.startswith("#"):
            continue
        file_part = target.split("#", 1)[0].split("?", 1)[0]
        if not file_part:
            continue
        resolved = os.path.normpath(os.path.join(base, file_part))
        if not os.path.exists(resolved):
            findings.error(rel, "broken link: " + target)
        elif confine_to is not None and not is_inside(resolved, confine_to):
            findings.error(rel, "link leaves the skill folder: " + target)


def list_dirs(path: str) -> list[str]:
    if not os.path.isdir(path):
        return []
    return sorted(
        name
        for name in os.listdir(path)
        if not name.startswith(".") and os.path.isdir(os.path.join(path, name))
    )


def check_skill(
    skill_dir: str,
    rel_dir: str,
    findings: Findings,
    hub: bool,
) -> dict[str, object] | None:
    """Check one skill folder. Returns its frontmatter, or None if unusable."""
    skill_md = os.path.join(skill_dir, "SKILL.md")
    rel_md = rel_dir + "/SKILL.md"
    if not os.path.isfile(skill_md):
        findings.error(rel_dir, "missing SKILL.md")
        return None
    text = read_text(skill_md)
    front, body = parse_frontmatter(text)
    if front is None:
        findings.error(rel_md, "missing YAML frontmatter")
        return None
    folder = os.path.basename(skill_dir.rstrip(os.sep))
    name = front.get("name")
    if not isinstance(name, str) or not name:
        findings.error(rel_md, "frontmatter: name is missing")
    else:
        if not NAME_RE.match(name):
            findings.error(rel_md, f"name '{name}' must match {NAME_RE.pattern}")
        if len(name) > 64:
            findings.error(rel_md, "name is longer than 64 characters")
        if name != folder:
            findings.error(
                rel_md, f"name '{name}' does not equal folder name '{folder}'"
            )
    description = front.get("description")
    if not isinstance(description, str) or not description:
        findings.error(rel_md, "frontmatter: description is missing")
    elif len(description) > MAX_DESCRIPTION:
        findings.error(
            rel_md,
            f"description has {len(description)} characters (max {MAX_DESCRIPTION})",
        )
    body_lines = len(body.strip("\n").split("\n")) if body.strip() else 0
    if body_lines > MAX_SKILL_LINES:
        findings.error(rel_md, f"body has {body_lines} lines (max {MAX_SKILL_LINES})")
    if hub and CONTEXT_HEADING not in body:
        findings.error(rel_md, f"missing '{CONTEXT_HEADING}' section")
    for root, dirs, files in os.walk(skill_dir):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        for filename in sorted(files):
            if filename.endswith(".md"):
                path = os.path.join(root, filename)
                rel_path = (
                    rel_dir
                    + "/"
                    + os.path.relpath(path, skill_dir).replace(os.sep, "/")
                )
                check_links(
                    path, rel_path, findings, confine_to=skill_dir if hub else None
                )
    return front


def scan_forbidden_paths(root: str, findings: Findings) -> None:
    for top in ("skills", "agents", "instructions", "templates"):
        for current, dirs, files in os.walk(os.path.join(root, top)):
            dirs[:] = [d for d in dirs if not d.startswith(".") and d != "__pycache__"]
            for filename in sorted(files):
                if filename.startswith(".") or filename.endswith(".pyc"):
                    continue
                path = os.path.join(current, filename)
                rel = os.path.relpath(path, root).replace(os.sep, "/")
                for number, line in enumerate(read_text(path).split("\n"), 1):
                    if any(token in line for token in FORBIDDEN_PATHS):
                        findings.error(f"{rel}:{number}", "absolute user path")
                        break


def check_hub(root: str, findings: Findings) -> None:
    skills_dir = os.path.join(root, "skills")
    total = 0
    vendored: list[tuple[str, str]] = []
    for name in list_dirs(skills_dir):
        front = check_skill(
            os.path.join(skills_dir, name), "skills/" + name, findings, hub=True
        )
        if front is None:
            continue
        description = front.get("description")
        if isinstance(description, str):
            total += len(description)
        meta = front.get("metadata")
        if isinstance(meta, dict) and meta.get("upstream"):
            vendored.append((name, str(meta["upstream"])))
    if total > MAX_TOTAL_DESCRIPTIONS:
        findings.error(
            "skills",
            f"descriptions total {total} characters (max {MAX_TOTAL_DESCRIPTIONS})",
        )
    if vendored:
        notices_path = os.path.join(root, "THIRD_PARTY_NOTICES.md")
        notices = read_text(notices_path) if os.path.isfile(notices_path) else None
        if notices is None:
            findings.error(
                "THIRD_PARTY_NOTICES.md", "missing, but vendored skills exist"
            )
        else:
            for name, _ in vendored:
                if name not in notices:
                    findings.error(
                        "THIRD_PARTY_NOTICES.md",
                        f"vendored skill '{name}' is not listed",
                    )
    scan_forbidden_paths(root, findings)
    check_instructions(root, findings)
    check_agents(root, findings)
    check_pipeline_config(root, findings)


def check_instructions(root: str, findings: Findings) -> None:
    folder = os.path.join(root, "instructions")
    if not os.path.isdir(folder):
        return
    for filename in sorted(os.listdir(folder)):
        if not filename.endswith(".instructions.md"):
            continue
        rel = "instructions/" + filename
        front, body = parse_frontmatter(read_text(os.path.join(folder, filename)))
        if front is None:
            findings.error(rel, "missing YAML frontmatter")
            continue
        if not front.get("applyTo"):
            findings.error(rel, "frontmatter: applyTo is missing")
        lines = [line for line in body.split("\n") if line.strip()]
        if len(lines) > MAX_INSTRUCTION_LINES:
            findings.error(
                rel,
                f"body has {len(lines)} non-empty lines (max {MAX_INSTRUCTION_LINES})",
            )


def check_agents(root: str, findings: Findings) -> None:
    for harness, suffix, keys in (
        ("copilot", ".agent.md", ("name", "description")),
        ("opencode", ".md", ("description", "mode")),
    ):
        folder = os.path.join(root, "agents", harness)
        if not os.path.isdir(folder):
            continue
        for filename in sorted(os.listdir(folder)):
            if not filename.endswith(suffix):
                continue
            rel = f"agents/{harness}/{filename}"
            front, _ = parse_frontmatter(read_text(os.path.join(folder, filename)))
            if front is None:
                findings.error(rel, "missing YAML frontmatter")
                continue
            for key in keys:
                if not front.get(key):
                    findings.error(rel, f"frontmatter: {key} is missing")


def load_json(root: str, rel: str, findings: Findings) -> object:
    """Return the parsed file, or None if it is absent or invalid."""
    path = os.path.join(root, rel)
    if not os.path.isfile(path):
        return None
    try:
        return json.loads(read_text(path))
    except ValueError as error:
        findings.error(rel, f"invalid JSON: {error}")
        return None


def check_pipeline_config(root: str, findings: Findings) -> None:
    models = load_json(root, "config/models.json", findings)
    if models is not None:
        check_models(models, "config/models.json", findings)
    load_json(root, "config/opencode.ci.json", findings)
    labels = load_json(root, "config/labels.json", findings)
    if labels is not None:
        check_labels(labels, "config/labels.json", findings)


def check_models(data: object, rel: str, findings: Findings) -> None:
    roles = data.get("roles") if isinstance(data, dict) else None
    if not isinstance(roles, dict):
        findings.error(rel, "missing 'roles' object")
        return
    for role in sorted(PIPELINE_ROLES - set(roles)):
        findings.error(rel, f"role '{role}' is missing")
    for role, entry in sorted(roles.items()):
        if role not in PIPELINE_ROLES:
            findings.error(rel, f"unknown role '{role}'")
            continue
        model = entry.get("model") if isinstance(entry, dict) else None
        if not isinstance(model, str) or not MODEL_RE.fullmatch(model):
            findings.error(rel, f"role '{role}': invalid model {model!r}")


def check_labels(data: object, rel: str, findings: Findings) -> None:
    if not isinstance(data, list):
        findings.error(rel, "must be a list of labels")
        return
    for index, label in enumerate(data):
        if not isinstance(label, dict):
            findings.error(rel, f"entry {index} is not an object")
            continue
        name = label.get("name")
        where = name if isinstance(name, str) else f"entry {index}"
        if not isinstance(name, str) or not name.startswith("ai:"):
            findings.error(rel, f"{where}: name must start with 'ai:'")
        color = label.get("color")
        if not isinstance(color, str) or not LABEL_COLOR_RE.fullmatch(color):
            findings.error(rel, f"{where}: color must be 6 hex digits")
        if not label.get("description"):
            findings.error(rel, f"{where}: description is missing")


def default_hub_skills() -> str:
    here = os.path.dirname(os.path.realpath(__file__))
    return os.path.realpath(os.path.join(here, "..", ".."))


def profile_keys(text: str) -> list[str] | None:
    """Return the keys listed under '## Agent profile', or None if the section is absent."""
    lines = text.split("\n")
    start = None
    for index, line in enumerate(lines):
        if line.strip().lower() == "## agent profile":
            start = index + 1
            break
    if start is None:
        return None
    keys: list[str] = []
    for line in lines[start:]:
        if line.startswith("## "):
            break
        match = re.match(r"^\s*[-*]\s+\**([A-Za-z][A-Za-z ]*?)\**\s*:", line)
        if match:
            keys.append(match.group(1).strip())
    return keys


def check_repo(root: str, hub_skills: str, findings: Findings) -> None:
    hub_names = set(list_dirs(hub_skills)) if os.path.isdir(hub_skills) else set()
    if not hub_names:
        findings.warn(
            hub_skills,
            "no hub skills found; name collisions and extensions not checked",
        )
    agents_md = os.path.join(root, "AGENTS.md")
    if not os.path.isfile(agents_md):
        findings.error("AGENTS.md", "missing")
    else:
        text = read_text(agents_md)
        count = len(text.rstrip("\n").split("\n"))
        if count > MAX_AGENTS_LINES:
            findings.error("AGENTS.md", f"{count} lines (max {MAX_AGENTS_LINES})")
        elif count > WARN_AGENTS_LINES:
            findings.warn(
                "AGENTS.md", f"{count} lines (target max {WARN_AGENTS_LINES})"
            )
        keys = profile_keys(text)
        if keys is None:
            findings.error("AGENTS.md", "missing '## Agent profile' section")
        else:
            for key in ("Checks", "Plans"):
                if key not in keys:
                    findings.error("AGENTS.md", f"Agent profile lacks key '{key}'")
        check_links(agents_md, "AGENTS.md", findings)
    for sub in REPO_SKILL_DIRS:
        for name in list_dirs(os.path.join(root, sub)):
            rel = sub + "/" + name
            check_skill(os.path.join(root, sub, name), rel, findings, hub=False)
            if name in hub_names:
                findings.error(rel, f"skill name collides with hub skill '{name}'")
    ext_dir = os.path.join(root, ".agents", "docs", "skills")
    if os.path.isdir(ext_dir) and hub_names:
        for filename in sorted(os.listdir(ext_dir)):
            if filename.endswith(".md") and filename[:-3] not in hub_names:
                findings.warn(
                    ".agents/docs/skills/" + filename,
                    f"extension refers to unknown hub skill '{filename[:-3]}'",
                )
    prompts = os.path.join(root, ".github", "prompts")
    if os.path.isdir(prompts):
        for filename in sorted(os.listdir(prompts)):
            if filename.endswith(".prompt.md"):
                findings.warn(
                    ".github/prompts/" + filename,
                    "prompt files are deprecated; migrate to a skill or extension",
                )


def run(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check an agent-hub or a repo using it."
    )
    parser.add_argument("--hub", metavar="PATH", help="check the hub repository")
    parser.add_argument("--repo", metavar="PATH", help="check a consuming repository")
    parser.add_argument(
        "--hub-skills",
        metavar="PATH",
        help="hub skills folder for --repo (default: the checker's own hub)",
    )
    args = parser.parse_args(argv)
    if not args.hub and not args.repo:
        parser.error("one of --hub or --repo is required")
    findings = Findings()
    if args.hub:
        if not os.path.isdir(args.hub):
            parser.error("not a directory: " + args.hub)
        check_hub(os.path.abspath(args.hub), findings)
    if args.repo:
        if not os.path.isdir(args.repo):
            parser.error("not a directory: " + args.repo)
        hub_skills = (
            os.path.realpath(args.hub_skills)
            if args.hub_skills
            else default_hub_skills()
        )
        check_repo(os.path.abspath(args.repo), hub_skills, findings)
    for level, path, msg in findings.items:
        print(f"{level} {path}: {msg}")
    print(f"{findings.errors} error(s), {findings.warnings} warning(s)")
    return 1 if findings.errors else 0


if __name__ == "__main__":
    sys.exit(run())
