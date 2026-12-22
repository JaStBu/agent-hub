# Phase 1 implementation plan: agent-hub (local skills hub)

Status: ready. Read [../concept.md](../concept.md) first; it defines the layer model (L0–L5), the contracts, and the skill list. This plan describes **how** to build it. If the concept and this plan disagree, this plan wins. Report every deviation in the final report.

## Goal and scope

Build the public repository `JaStBu/agent-hub` (MIT) in `/Users/jan-stefanburger/Code/agent-hub`:

- 10 generic skills
- 3 Copilot role agents
- 1 personal instructions file
- templates
- a mechanical checker
- an installer
- CI

Install the hub locally and migrate `pytasting`, `sast-hub` and `sn-infra` to the layer model.

**Out of scope:**

- Phase 2: workflows, OpenCode agents, `config/models.yml`, GitHub App
- VS Code plugin packaging
- Claude Code and Codex targets, beyond an optional, untested installer flag being absent
- Repos other than the three named
- Pushing to GitHub. The user creates the GitHub repo and pushes.

## Acceptance criteria

1. Running `python3 skills/docs-audit/scripts/check_agent_setup.py --hub .` in agent-hub exits with 0. `uv run pytest`, `uv run ruff check`, shellcheck and actionlint pass.
2. `scripts/install.sh` is idempotent and creates only symlinks. A second run reports `0 changed`. It never overwrites or deletes a non-symlink, or a symlink that points outside agent-hub. `--uninstall` removes exactly the links it owns. `--dry-run` changes nothing.
3. After installation, a new VS Code Copilot agent-mode chat in any folder lists each hub skill exactly once (`/` menu) and applies the L0 instructions. This is a manual check.
4. `check_agent_setup.py --repo <repo>` exits with 0 for `pytasting`, `sast-hub` and `sn-infra`.
5. `pytasting` has no `.github/prompts/` anymore. `sn-infra` has no `vendor-research` skill anymore. No migrated repo has a skill whose name matches a hub skill.
6. Every vendored skill carries `metadata.upstream` and is listed in `THIRD_PARTY_NOTICES.md`.

## Rules for the implementing session

- **Before writing:** read the concept, this plan, and every file before you change it.
- **Todos:** create one todo per phase and keep it updated. After each phase, run that phase's checks. Make at most 3 fix attempts per error. Never weaken or skip tests.
- **Git, agent-hub:** `git init -b main`, and commit at the end of each phase (Conventional Commits, `Co-authored-by` trailer as configured). The commit subject ends with `(phase-1 P<N>)`, e.g. `feat: add installer (phase-1 P2)`. In migrated repos use the same suffix with the phase number.
- **Git, migrated repos:**
  1. Check `git status`. If the tree is dirty, ask the user.
  2. Create the branch `chore/agent-hub-layer-model` from up-to-date `main`.
  3. Commit there.
  4. Never push. Never open PRs.
- **Dependencies:** install none, except the `pytest` and `ruff` dev group in agent-hub. Run shellcheck and actionlint through `uvx --from shellcheck-py shellcheck` and `uvx --from actionlint-py actionlint`.
- **Python:** scripts use the standard library only (no PyYAML). They must run with the macOS system `python3` (3.9+).
- **Shell:** must be compatible with bash 3.2, the macOS default: no associative arrays, no `readlink -f` (use a Python or `cd -P` fallback). Use `set -euo pipefail`.
- **Content:**
  - All repo content is in English. Report to the user in German.
  - No secrets.
  - No absolute user paths (`/Users/...`) in skills, agents, instructions or templates. Use `~` only where a harness path is meant.
- **Files outside repos:** ask before deleting anything outside a git repository (phase 10).
- **Interactive points:** stop and ask the user at phases 6 (model names), 7 (VS Code verification) and 10 (deletion).
- **Model-switch stops:** stop **before phase 4** (stop M1) and **after phase 5** (stop M2). See *Model-switch stops* below. These stops are mandatory, even if everything is green and the user said "without follow-up questions".

## Model-switch stops

Phases 4–5 (writing and adapting the skills) are the quality-critical part, and the user may want a different model for them than for the scaffolding and migration phases.

**Procedure at stop M1 (after phase 3 is committed) and stop M2 (after phase 5 is committed):**

1. Make sure the working tree of agent-hub is clean and the last phase is committed.
2. Mark the next phase's todo as `pending`, not `in_progress`.
3. Output a short status in German: completed phases, check results, the last commit hash, and the next phase.
4. Tell the user they can now switch the model, then continue. Give both options:
   - **Same chat:** switch the model in the chat's model picker and reply `weiter`.
   - **New chat:** start a new agent-mode chat with the chosen model and this resume prompt (output it as one copyable code block, with `<N>` filled in):

     ```text
     Continue the plan #file:/Users/jan-stefanburger/Code/agent-hub/docs/plans/phase-1.md from phase <N>.
     Read #file:/Users/jan-stefanburger/Code/agent-hub/docs/concept.md and the plan first.
     Follow the Resume rule of the plan. Report in German.
     ```

5. End the turn. Do not continue until the user replies.

**Resume rule (applies to every new chat that continues this plan):**

1. Determine the completed phases from `git -C /Users/jan-stefanburger/Code/agent-hub log --oneline` (suffix `(phase-1 P<N>)`), and for phases 8–9 from the branch `chore/agent-hub-layer-model` in the migrated repos.
2. If the start phase named by the user does not match the first uncommitted phase, ask before continuing.
3. Do not redo committed phases. Before starting, rerun the last completed phase's checks to confirm the baseline. Then create the todos for the remaining phases and continue.
4. All stops that are still ahead (M2, phases 6, 7 and 10) remain in force.

## Target layout of agent-hub

```text
agent-hub/
  AGENTS.md  README.md  LICENSE  THIRD_PARTY_NOTICES.md  pyproject.toml  .gitignore
  instructions/agent-hub.instructions.md
  skills/
    plan-feature/SKILL.md
    implement-plan/SKILL.md
    review-changes/SKILL.md
    web-research/SKILL.md
    write-adr/SKILL.md          (+ assets/adr-template.md)
    self-improve/SKILL.md       (+ delegate.md)
    compact-docs-writer/SKILL.md (+ scripts/check-doc.sh)
    context-checkup/SKILL.md
    docs-audit/SKILL.md         (+ scripts/check_agent_setup.py)
    agentify-repo/SKILL.md      (+ references/target-structure.md, references/harness-matrix.md)
  agents/copilot/{planner,implementer,reviewer}.agent.md
  templates/AGENTS.md  templates/skill-extension.md
  scripts/install.sh
  tests/test_check_agent_setup.py  tests/test_install.py
  docs/concept.md  docs/workflow.md  docs/adr/{template.md,0001-*.md,0002-*.md,0003-*.md}
  .github/workflows/ci.yml
```

## Shared definitions (binding for all phases)

### Repository context block

Every hub skill contains this section right after its title. Adapt only `<skill>`:

```markdown
## Repository context

1. Read the repo's entry file (`AGENTS.md`, else `CLAUDE.md` or `.github/copilot-instructions.md`) and its `## Agent profile` section, if any. Repo rules override this skill's defaults.
2. If `.agents/docs/skills/<skill>.md` exists, read it and apply it as an extension of this skill.
3. No profile (foreign repo): derive commands and conventions from README, CONTRIBUTING, manifests and CI config. Do not add hub conventions (profile, `.agents/docs`, plan folders) to such a repo unless the user asks.
```

### Agent profile

The `## Agent profile` section in a repo's `AGENTS.md` is a bullet list with `Key: value`. Recognised keys:

| Key | Required | Meaning / default |
|---|---|---|
| `Checks` | yes | `;`-separated commands, or `none` |
| `Plans` | yes | Plan file pattern, default `docs/plans/<slug>.md` (committed on the feature branch, deleted before merge). It may name a repo skill instead, e.g. sn-infra. |
| `Architecture` | no | Living architecture doc, updated after each implementation |
| `ADRs` | no | ADR folder and template |
| `Content language` | no | Default English |

Unknown keys are allowed.

### Headless rule

`plan-feature` and `implement-plan` must also work when the user cannot be asked (CI, Phase 2). Treat the session as headless when the request says so (`headless`, `non-interactive`) or the environment variable `AGENT_HUB_HEADLESS=1` is set.

- `plan-feature` in headless mode: write open questions into the plan, set `Status: needs-input`, and stop.
- `implement-plan` in headless mode: never ask. At a blocking point, stop and report.

## Phases

### Phase 0: Bootstrap

1. `git init -b main`.
2. Create `LICENSE` (MIT, `Copyright (c) 2026 JaStBu`).
3. Create `.gitignore` (`.venv/`, `__pycache__/`, `.pytest_cache/`, `.ruff_cache/`).
4. Create `pyproject.toml`:
   - `[project]` name `agent-hub`, version `0.1.0`, `requires-python = ">=3.9"`, no dependencies
   - `[dependency-groups] dev = ["pytest", "ruff"]`
   - ruff target `py39`
   - `[tool.pytest.ini_options] testpaths = ["tests"]`
   - not a package: `[tool.uv] package = false`
5. Create `AGENTS.md` for working **on** the hub (at most 30 lines):
   - one-liner, link to `docs/concept.md`
   - rules: budgets, the context block is mandatory, vendored skills keep `metadata.upstream`, run the checker
   - its own `## Agent profile`: Checks = the commands from *Verification*; Plans `docs/plans/<slug>.md`; ADRs `docs/adr/`
6. Create `docs/adr/template.md`. Copy the format from `sast-hub/docs/adr/template.md`.
7. Write three ADRs (Status Accepted, Date 2026-12-22):
   - **0001 Distribution via home-directory symlinks.** Alternatives: VS Code plugin; side-by-side agent-toolkit install; copies per repo. Reasons as in the concept.
   - **0002 Layer model and agent profile contract.**
   - **0003 Vendoring policy.** Pin the upstream commit, record it in `metadata.upstream` plus `THIRD_PARTY_NOTICES.md`, adapt freely, and do updates by manual diff against upstream.
8. Commit `docs/concept.md` and this plan as they are.

**Check:** `uv sync` works.

### Phase 1: Checker, tests, CI

Create `skills/docs-audit/scripts/check_agent_setup.py`. Output: one line per finding, `ERROR|WARN <path>: <message>`, and a summary. The exit code is 1 if there is any ERROR.

**Mode `--hub PATH`:**

- every `skills/*/` has a `SKILL.md` with YAML frontmatter (parse `key: value`, quoted strings, and one level of nested `metadata:`)
- `name` matches `^[a-z0-9]+(-[a-z0-9]+)*$`, has at most 64 characters, and equals the folder name
- `description` is present and has at most 400 characters
- the sum of all descriptions is at most 3500 characters
- the body has at most 500 lines
- the body contains `## Repository context`
- relative Markdown links resolve and stay inside the skill folder (no `../`); `http(s):` and `#` anchors are ignored
- no `/Users/` or `/home/` anywhere in `skills/`, `agents/`, `instructions/` or `templates/`
- the vendored skills (those with `metadata.upstream`) are listed in `THIRD_PARTY_NOTICES.md`
- `instructions/*.instructions.md` has at most 25 non-empty body lines and an `applyTo` field
- `agents/copilot/*.agent.md` has `name` and `description`

**Mode `--repo PATH [--hub-skills PATH]`:**

The default for `--hub-skills` is the checker's own `../../` (the hub `skills/` folder, resolved with `os.path.realpath`).

- `AGENTS.md` exists: ERROR if missing
- more than 40 lines: WARN; more than 60 lines: ERROR
- `## Agent profile` exists with `Checks` and `Plans`
- relative links in `AGENTS.md` resolve
- repo skills in `.agents/skills`, `.github/skills`, `.claude/skills`, `.opencode/skills` pass the same frontmatter and budget checks as hub skills, except the context block and the total budget. Their relative links must resolve, but may leave the skill folder (e.g. `../../../AGENTS.md`).
- repo skill names do not collide with hub skill names (ERROR)
- `.agents/docs/skills/<x>.md` refers to an existing hub skill `<x>` (WARN otherwise)
- `.github/prompts/*.prompt.md` exists: WARN (deprecated; migrate to skills)

Tests go in `tests/test_check_agent_setup.py`. Use fixtures built in `tmp_path`. Cover at least:

- a valid hub
- a name/folder mismatch
- a too-long description
- a total budget overflow
- a missing context block
- an escaping link
- an absolute path
- a vendored skill without a notice entry
- a valid repo
- a missing profile
- a name collision
- an AGENTS.md longer than 60 lines

The CI workflow `.github/workflows/ci.yml` runs on push and PR to main, with `permissions: contents: read`:

- `actions/checkout`, `astral-sh/setup-uv`, pinned by major version like in sast-hub (look up the current majors there)
- `uv sync --locked`
- `uv run ruff check`
- `uv run ruff format --check`
- `uv run pytest`
- the checker in `--hub .` mode
- shellcheck on `scripts/*.sh` and `skills/*/scripts/*.sh`
- actionlint

Do **not** use the sast-hub or secops-hub reusable workflows. They are private, and a public repo cannot call them.

**Check:** all of the above locally. In `--hub` mode, the checker may report the not-yet-existing skills. Run it as ERROR-free only from phase 5 on.

### Phase 2: Installer

Create `scripts/install.sh [--targets LIST] [--dry-run] [--uninstall] [-h]`. The hub root is derived from the script location (`cd -P`), so the clone can live anywhere. Targets are comma-separated; the default is `agents,copilot,opencode`.

| Target | Source | Link |
|---|---|---|
| `agents` | `skills/<name>/` | `~/.agents/skills/<name>` |
| `copilot` | `instructions/agent-hub.instructions.md` | `~/.copilot/instructions/agent-hub.instructions.md` |
| `copilot` | `agents/copilot/<f>.agent.md` | `~/.copilot/agents/<f>.agent.md` |
| `copilot-skills` (opt-in) | `skills/<name>/` | `~/.copilot/skills/<name>` |
| `opencode` | `instructions/agent-hub.instructions.md` | `~/.config/opencode/AGENTS.md` |

**Behaviour:**

- Create parent directories as needed.
- Link already correct: count it as `ok`.
- Our own link with a wrong target, i.e. it points into this hub: replace it (`changed`).
- A non-symlink, or a symlink pointing outside the hub: never touch it; print `SKIP (foreign)` and continue. The exit code is 0, but the summary shows the skip count.
- Prune: remove our links whose hub source no longer exists (`removed`).
- `--uninstall`: remove only links that point into this hub.
- `--dry-run`: print the actions, change nothing.
- Use `$HOME` throughout, so tests can redirect it.
- At the end, print `ok/changed/removed/skipped` counts and a hint to reload VS Code.

`tests/test_install.py` runs the script via `subprocess` with `HOME=tmp_path`. Cover:

- a fresh install
- idempotence (second run `changed=0`)
- a foreign file left untouched
- a foreign symlink left untouched
- a stale own link pruned after the source is removed (use a temporary copy of the hub)
- uninstall
- dry-run with no filesystem change
- an unknown target, which must exit non-zero

**Check:** `uv run pytest`, shellcheck.

### Phase 3: L0 instructions and templates

Create `instructions/agent-hub.instructions.md`. Frontmatter: `applyTo: "**"`, plus `name` and `description`. The body has at most 25 lines and covers these rules, in compact wording:

1. **Precedence:** the user's request, then repo rules (`AGENTS.md`, repo skills and docs), then these rules, then hub skill defaults.
2. **Drift:** code and current configuration beat documentation. If they disagree, follow the code, say so, and propose a doc fix.
3. **Git:** do not commit, push, or create or switch branches unless the user, the repo rules or the plan being executed say so.
4. **Language:** answer in the user's language. Write repo content in the repo's language (Agent profile, else the existing content).
5. **Plans:** follow the repo's `Plans` profile key. In repos without a profile, keep plans in the chat or the session workspace, not in the repo.
6. **Foreign repos:** never add agent files or hub conventions unless asked.
7. **Self-improve:** when the user corrects you on something that docs or skills should have covered, note it. After the task, offer the `self-improve` skill once, listing all noted lessons.
8. **Secrets:** never put secrets or personal identifiers in files, commands, queries or URLs.

`templates/AGENTS.md`: a lean index skeleton with these parts, plus an HTML comment at the top saying "delete comments; keep under 40 lines":

- a one-line purpose
- `## Rules` (only hard constraints the code cannot reveal)
- `## Agent profile` (all keys, with defaults)
- `## Docs` (links, each with a "read when …" hook)

`templates/skill-extension.md`: a skeleton for `.agents/docs/skills/<skill>.md`:

- title `# <skill> — <repo> extension`
- one line that this file extends the hub skill and only adds or overrides the listed points
- sections `## Additional rules` and `## Overrides`

**Check:** the checker shows no errors for `instructions/` and `agents/`.

> **STOP M1: model switch.** Phase 3 must be committed. Follow *Model-switch stops* and wait for the user before starting phase 4.

### Phase 4: Own skills

Each skill starts with frontmatter (`name`, `description` of at most 400 characters with concrete trigger phrases in English and German, `license: MIT`, optional `argument-hint`), then `# Title`, then the context block. Write compactly: rules as bullets, no filler. Body sizes are guidelines.

**`plan-feature`** (about 120 lines). Port `pytasting/.github/prompts/plan-feature.prompt.md`. Keep the architecture guidelines and the plan sections. The changes:

- **Modes:**
  - *create* is the default.
  - *revise* applies when the request names an existing plan file or gives review feedback (chat or PR comments). It updates in place, moves resolved open questions into the relevant section, never silently drops user decisions, and keeps the plan file name.
- **Plan path:**
  - Use the profile key `Plans`, else `docs/plans/<slug>.md`, with a kebab-case slug of 2–4 words.
  - In a foreign repo without a profile, ask where to save it (or follow rule L0-5).
  - If `Plans` names a repo skill instead of a path, hand over to that skill.
- **Header lines:** `Status: draft | needs-input | ready` and an optional `Source: <issue URL>`.
- **Sections** as in the old prompt:
  - goal and scope with out-of-scope items
  - acceptance criteria
  - relevant files (change / create / must not touch)
  - implementation phases with checks
  - verification (exact commands, manual steps marked)
  - assumptions, risks, open points
  - documentation impact (self-contained; never reference the plan file)
- **Input:** read the `Architecture` doc, README, and the affected sources and tests. Never guess names or commands.
- **Questions:** at most 5, in one round. Headless: follow the *Headless rule*.
- **Output:** no generated coding prompt anymore. Instead, finish with:
  - the next step: open a **new** chat and run `/implement-plan <plan path>` (or select the `implementer` agent)
  - 1–3 sentences on what the user should review most carefully
- Planning only: create or modify only the plan file.

**`implement-plan`** (about 90 lines). Port the coding-AI rules from the old prompt's step 4:

- Read the plan, the `Architecture` doc and README first. Read each file completely before changing it, and rely on the current content, not on line numbers in the plan.
- The plan is binding. A deviation is allowed only if a step is infeasible, and must be justified in the report.
- Create one todo per phase. Run the phase's checks after each phase, plus the profile `Checks` at the end. Make at most 3 attempts per error. Never weaken, skip or delete tests.
- Change only the files listed in the plan. Install no dependencies the plan doesn't list. No commits unless the plan or the user says so. No temporary files left behind.
- Afterwards, apply *Documentation impact*. Search the repo for the plan's file name, excluding the plan itself, and remove every reference. Do not delete the plan file.
- If `Status` is not `ready`: in interactive mode, ask whether to proceed; in headless mode, stop.
- **Final report:**
  - changes per phase
  - check results, including the test count
  - the result of each verification step
  - the reference search result
  - deviations, or "no deviations"
  - open issues
  - a hint to offer `self-improve` if corrections happened

**`web-research`** (about 70 lines). Generalise `sn-infra/.agents/skills/vendor-research/SKILL.md`. Keep:

- read-only
- privacy rules for queries (generic list: secrets, IPs, hostnames, domains, serials, MACs, contract numbers)
- the source ranking: official docs, release notes and datasheets → vendor staff → reputable third party → community as a hint only
- the applicability check (model, version, region, date)
- cross-checking
- the output format: question, answer, findings table with retrieval date, confidence high/medium/low, implications, open points
- subagent use, one question per subagent

Remove the SpatzenNest specifics; they move to the sn-infra extension in phase 9. Add "repository first: check the repo docs before researching; external facts never override the documented situation".

**`write-adr`** (about 50 lines):

- The ADR folder comes from the profile `ADRs`, else the first existing of `docs/adr`, `docs/decisions`, `adr`. If none exists, ask before creating `docs/adr/`.
- The template is the folder's `template.md`, else `assets/adr-template.md`, a copy of the sast-hub template.
- Number: next zero-padded 4-digit number; file name `NNNN-<kebab-title>.md`.
- Never silently reverse a decision. A new ADR supersedes the old one, and the old one's status is set to `Superseded by ADR-NNNN`.
- Update an ADR index if one links ADRs (e.g. `docs/README.md`).
- Content: context, decision, alternatives considered, consequences, all short.

**`docs-audit`** (about 70 lines):

1. Run `python3 <this skill's folder>/scripts/check_agent_setup.py --repo <root>` and report the results.
2. For `AGENTS.md` and each doc it links: extract checkable claims (paths, commands, script names, versions, config keys, workflow names) and verify them against the working tree (file exists, command defined in a manifest or CI, version matches the lock file or manifest).
3. Flag plan files under the `Plans` path on the default branch as leftovers.
4. Report a table: `# | doc:line | claim | reality | proposed fix`.
5. Apply fixes only after the user confirms. Use `compact-docs-writer` style.
6. Lessons about recurring drift go to `self-improve`.

Read-only until confirmed.

**Check:** the checker in `--hub .` mode shows no errors for these five skills (others are still missing). Review each skill once in full.

### Phase 5: Vendored skills

Copy from upstream `https://github.com/eai-org/agent-toolkit`, commit `87d5834c852238618a384323c80cbd7f5302e968` (2026-12-22). Clone shallowly into a temporary folder and delete it afterwards.

| Upstream | Hub name | Files |
|---|---|---|
| `skills/self-improve` | `self-improve` | `SKILL.md`, `delegate.md` |
| `skills/compact-docs-writer` | `compact-docs-writer` | `SKILL.md`, `scripts/check-doc.sh` |
| `skills/context-checkup` | `context-checkup` | `SKILL.md` |
| `skills/fresh-eyes-review` | `review-changes` | `SKILL.md` |
| `skills/agentify-project` | `agentify-repo` | `SKILL.md`, `references/target-structure.md`, `references/agent-matrix.md` → rename to `harness-matrix.md` |

**For every vendored skill:**

- Set `license: MIT` and `metadata.upstream: "eai-org/agent-toolkit@87d5834 skills/<upstream-name> v<upstream version>"`. Keep `metadata.version` as the upstream version with a suffix `-hub.1`.
- Add the context block.
- Remove or rewrite references to upstream skills that are not vendored (`memory-doctor`, `compact-skill-creator`, `generate-lessons`, `handover`, and others; grep for them). Point to hub equivalents where they exist, otherwise drop them.
- Replace Claude-first defaults (`CLAUDE.md`, `.claude/...`, `~/.claude/...`) with the harness list Copilot (VS Code, CLI) and OpenCode. Keep Claude and Codex only as one optional line where it matters.
- Keep the descriptions within budget and add German trigger phrases where useful.

**Per-skill adaptations:**

- **`self-improve`:**
  - Remove *Autoaccept*. Confirmation is always required.
  - Add a placement table for the layers L0–L5 from the concept. Resolve hub file locations with the realpath of the linked skill or instructions file (`python3 -c 'import os,sys;print(os.path.realpath(sys.argv[1]))' <path>`).
  - Hub changes (L0, L1) are announced as "change in agent-hub (separate commit/PR there)".
  - In foreign repos: offer repo lessons as text for an upstream issue or PR, or as a personal L0 rule. Never write into the foreign repo unasked.
  - Phase 2 hook: lessons can come from PR review comments (one sentence).
- **`compact-docs-writer`:** keep the script. It must pass shellcheck; fix only what shellcheck reports.
- **`context-checkup`:**
  - Inventory for Copilot: `~/.copilot/copilot-instructions.md`, `~/.copilot/instructions/**`, repo `AGENTS.md` (+ nested), `.github/copilot-instructions.md`, `.github/instructions/**`, skill descriptions from `~/.agents/skills`, `~/.copilot/skills`, `.agents/skills`, `.github/skills`, custom agents, and MCP servers from `.vscode/mcp.json` and the user's `mcp.json`.
  - Inventory for OpenCode: `~/.config/opencode/AGENTS.md`, the `instructions` in `opencode.json(c)`, and skills.
  - Report an estimated token count per item (characters / 4) and fixes.
- **`review-changes`:**
  - Inputs are the base ref (default: merge base with the default branch), the plan file if given, and the repo rules.
  - Prefer a fresh-context subagent. Otherwise run in the session and state the caveat.
  - Output findings by severity with file:line. Read-only.
  - Mention that the `reviewer` agent with a different model family gives the most independent review.
- **`agentify-repo`:**
  - The target structure is the layer model: lean `AGENTS.md` from `templates/` (describe it inline; the hub template path is not reachable from the skill, so embed the skeleton in `references/target-structure.md`), the Agent profile, `.agents/skills`, `.agents/docs/skills/` extensions, `docs/plans/<slug>.md` committed and deleted before merge (replacing upstream's gitignored `.agents/plans`), and no `CLAUDE.md` by default.
  - Migrate `.github/prompts/*.prompt.md` into repo skills or skill extensions.
  - Remove repo skills that duplicate hub skills, after a diff and confirmation.
  - Shorten skill descriptions.
  - Audit with the checker from `docs-audit`. The path is the sibling skill folder `../docs-audit/scripts/check_agent_setup.py` resolved via realpath. If it is not found, skip it with a note.
  - Only on explicit request in foreign repos.

Create `THIRD_PARTY_NOTICES.md` with the upstream name, URL, commit, the list of files and their hub names, and the full MIT license text of the upstream.

**Check:** `check_agent_setup.py --hub .` shows **no errors**, and the total description budget holds. shellcheck passes on `check-doc.sh`. `grep -rn -E 'memory-doctor|compact-skill-creator|generate-lessons|handover' skills/` returns nothing.

> **STOP M2: model switch.** Phase 5 must be committed. Follow *Model-switch stops* and wait for the user before starting phase 6.

### Phase 6: Copilot role agents (interactive)

First read `https://code.visualstudio.com/docs/agents/reference/custom-agent-file-reference` and verify the frontmatter fields and tool names. Then **ask the user** for the exact model names from the VS Code model picker. Propose this mapping:

- `planner`: the strongest reasoning model
- `implementer`: a strong coding model
- `reviewer`: a different model family than `implementer`

Each agent should list 1–2 fallbacks. Use `model-policy: preferred`.

| Agent | Purpose | Tools | Body |
|---|---|---|---|
| `planner` | Plan only | read, search, web, edit (the body restricts it to the plan file), todos | "Use the `plan-feature` skill. Never change files other than the plan." |
| `implementer` | Execute a plan | all default tools | "Use the `implement-plan` skill." |
| `reviewer` | Review only | read, search, web (no edit, no terminal except read-only git) | "Use the `review-changes` skill. Never edit files." |

Use the `skills:` frontmatter if the reference supports it. No `handoffs` (deprecated; separate chats are intended). Each body has at most 10 lines.

**Check:** the checker shows no errors.

### Phase 7: Local installation and VS Code verification (interactive)

1. Run `scripts/install.sh --dry-run`, show the output to the user, then `scripts/install.sh`, then a second run (expect `changed=0`).
2. **Ask the user** to reload VS Code and check the following. These are manual checks; give exact instructions.
   1. In a **new** Copilot agent-mode chat in `pytasting`: does `/` list `plan-feature` and the other hub skills exactly once?
   2. Ask "Which personal instructions apply?". Does the agent name the L0 rules (or does the chat's References or Debug view show `agent-hub.instructions.md`)?
   3. Are the agents `planner`, `implementer` and `reviewer` selectable?
   4. Repeat check 1 in a folder outside `~/Code` without `AGENTS.md`, e.g. `/tmp/hub-test`.
3. Decision rule:
   - Skills listed once: keep the default targets.
   - Skills **missing**: rerun with `--targets agents,copilot,copilot-skills,opencode` and repeat check 1. If they now appear once, make `copilot-skills` part of the default.
   - Skills listed **twice** (Copilot reads both folders): keep the default without `copilot-skills`. If duplicates persist anyway, report this to the user and stop phase 7.
   - Record the result in README (installation section) and, if the default changes, in `install.sh` and the ADR 0001 consequences.
4. Optional, if `opencode` is installed: `opencode run "List the skills you can use"`. Otherwise skip it and note it in the report.

### Phase 8: Migrate pytasting (public)

On branch `chore/agent-hub-layer-model`:

1. Create `AGENTS.md` from the template, at most 30 lines:
   - Purpose: the README one-liner.
   - Rules: tests only use data from `tests/` (`tmp_path`, `tests/fixtures/data`); the package contains code only, the data lives in separate repos. Take further rules from the README only if they are hard constraints.
   - Profile:
     - Checks: `uv run pytest`; `uv run ruff check`; `uv run ruff format --check`. Verify them against `.github/workflows/ci.yml`.
     - Plans: `docs/plans/<slug>.md`.
     - Architecture: `docs/IMPLEMENTATION_PLAN.md` (living overview; update after each feature).
     - Content language: English.
   - Docs: README, `docs/IMPLEMENTATION_PLAN.md`.
2. Delete `.github/prompts/plan-feature.prompt.md` and the empty `.github/prompts/`.
3. If README or `docs/` mention `PLAN_<NAME>.md` or `.github/prompts`, update them to the new convention.
4. Run `check_agent_setup.py --repo ../pytasting`, then `uv run pytest`, which must still pass. Commit.

### Phase 9: Migrate sast-hub and sn-infra

**sast-hub** (branch `chore/agent-hub-layer-model`):

1. Keep the existing `AGENTS.md` wording. Add `## Agent profile`:
   - Checks: `uv run pytest`; `uv run sast-hub run`; actionlint for workflow changes. Verify them against `docs/development.md` and CI.
   - Plans: `docs/plans/<slug>.md`.
   - Architecture: `docs/architecture.md`.
   - ADRs: `docs/adr/` (template `docs/adr/template.md`).
   - Content language: English.
2. Remove the now-duplicated "Validate with …" rule bullet.
3. Run the checker in `--repo` mode, then `uv run pytest`. Commit.

**sn-infra** (branch `chore/agent-hub-layer-model`):

1. Create `.agents/docs/change-management.md` from the AGENTS.md sections *Change management conventions* and *Determine the active change*. Move them verbatim, then compact them without losing rules (`compact-docs-writer` style).
2. Create `.agents/docs/skills/web-research.md` as an extension, from the AGENTS.md section *External research* plus the SpatzenNest-specific parts of `vendor-research`:
   - when to research (examples)
   - repository first
   - pin models and firmware from `00_cmdb.md`
   - vendor source examples (help.ui.com, techspecs.ui.com, community.ui.com/releases, kb.synology.com, …)
   - extra privacy items (DynDNS hostnames, contract numbers)
   - *Persisting* rule 7
   - "Implications for SpatzenNest" as an extra output item
3. Slim down `AGENTS.md` to at most 60 lines (target about 45):
   - keep *Repository purpose* (compacted), *Language*, *Documentation map*, *Source of truth* and *Safety*
   - add `## Agent profile`:
     - Checks: `none` (Markdown only)
     - Plans: change requests via the `plan-cr` skill (`change_management/`); do not use `plan-feature`
     - Content language: English
   - add a `## Docs` index with "read when …" hooks for `.agents/docs/change-management.md`, `change_management/cr-00_template.md` and the web-research extension
4. Delete `.agents/skills/vendor-research/`.
5. Update `plan-cr` and `inspect`:
   - The *Prerequisite* sentences name AGENTS.md sections that have moved. Point them to `AGENTS.md` and `.agents/docs/change-management.md`.
   - Replace the links to the `vendor-research skill` with "a subagent following the `web-research` skill (hub) plus [.agents/docs/skills/web-research.md](../../docs/skills/web-research.md)".
   - Replace *External research in AGENTS.md* with the extension file.
   - Shorten each `description` to at most 400 characters. Keep the key English and German trigger phrases.
   - Change nothing else in the procedures.
6. Search for leftover references with `grep -rn -E 'vendor-research|External research|Change management conventions|Determine the active change' .`. Fix every hit outside git history.
7. Run the checker in `--repo` mode. Commit.

### Phase 10: Workflow doc, README, cleanup (interactive)

1. Create `docs/workflow.md`: port `/Users/jan-stefanburger/Code/AI_CODING.md`, updated for skills:
   1. Plan with `/plan-feature` or the `planner` agent.
   2. Review the plan.
   3. Open a new chat and run `/implement-plan <path>` or use the `implementer` agent.
   4. Run `/review-changes` or the `reviewer` agent.
   5. Finish: move lasting information into the `Architecture` doc or README, delete the plan in the same PR.
   6. Use `/self-improve` after corrections and run `/docs-audit` monthly.

   Keep the principles (separate chats, one feature per plan, living overview). Drop the outdated statement about the read-only Plan agent and the prompt-file parts.
2. Create `README.md` (at most 80 lines): purpose, layer model (a short table plus a link to the concept), installation (clone anywhere, `scripts/install.sh`, targets, uninstall, update via `git pull`, the phase 7 result), using the hub in a repo (template, profile, extensions, `agentify-repo`), the skill list (one line each), the checker commands, the license and third-party notices.
3. **Ask the user** whether to delete `/Users/jan-stefanburger/Code/AI_CODING.md` and `/Users/jan-stefanburger/Code/plan-feature.prompt.md`. Neither is in git, so deleting them is irreversible. Do not touch `PYTHON.md`.
4. Delete this plan file (`docs/plans/phase-1.md`) **only after** the user confirms the final report. Move durable content into README, ADRs or the concept first. Update `docs/concept.md`: set its status line to "Phase 1 implemented on <date>" and remove the link to this plan.
5. Final commit.

## Verification

Run in `/Users/jan-stefanburger/Code/agent-hub` unless noted otherwise.

1. `uv sync --locked && uv run ruff check && uv run ruff format --check && uv run pytest`: all green. Report the test count.
2. `python3 skills/docs-audit/scripts/check_agent_setup.py --hub .`: exit code 0, no ERROR.
3. `uvx --from shellcheck-py shellcheck scripts/*.sh skills/*/scripts/*.sh`: no findings.
4. `uvx --from actionlint-py actionlint`: no findings.
5. `scripts/install.sh` twice: the second run reports `changed=0 removed=0`. `ls -la ~/.agents/skills ~/.copilot/agents ~/.copilot/instructions` shows only links into agent-hub (plus any pre-existing foreign entries).
6. Run `HOME=$(mktemp -d) scripts/install.sh && HOME=<same> scripts/install.sh --uninstall`. Afterwards no links remain (this is covered by the tests too).
7. For each of `../pytasting`, `../sast-hub`, `../sn-infra`, `python3 skills/docs-audit/scripts/check_agent_setup.py --repo <path>` exits with 0.
8. `cd ../pytasting && uv run pytest` and `cd ../sast-hub && uv run pytest`: still green.
9. Manual: the four VS Code checks from phase 7.
10. Manual smoke test: in a new chat in `pytasting`, run `/plan-feature` with a trivial feature, e.g. "add a `--version` flag" (check first whether it already exists; if so, choose another trivial one). Expect a plan at `docs/plans/<slug>.md` with all sections and the next-step hint. Delete the test plan afterwards; do not commit it.

## Assumptions, risks, open points

- **Copilot skill discovery** in `~/.agents/skills` is documented inconsistently (cheat sheet: yes; VS Code harness table: `~/.copilot/skills` only). Phase 7 decides this empirically.
- **Duplicates:** the precedence between a repo skill and a hub skill of the same name is undocumented. The checker forbids collisions in our repos. In foreign repos a duplicate name may shadow a hub skill; this is accepted.
- **Shared OpenCode file:** `~/.config/opencode/AGENTS.md` receives the instructions file including its frontmatter. This is harmless text for OpenCode. If the file already exists as a regular file, the installer skips it and the user decides.
- **Model names** in Copilot agents change over time. `model-policy: preferred` with fallbacks avoids hard failures.
- **Upstream drift** of agent-toolkit is intended (vendoring). Updates are a manual diff against `metadata.upstream`.
- **Public repo:** agent-hub must contain no private repo knowledge. sn-infra specifics stay in sn-infra.
- **Not covered:** Claude Code and Codex targets, the VS Code plugin format, and Phase 2.

## Documentation impact

- agent-hub: README, `docs/workflow.md`, ADRs 0001–0003, `docs/concept.md` status line, `THIRD_PARTY_NOTICES.md`.
- pytasting: new `AGENTS.md`; README or docs only if they reference the old prompt or plan convention.
- sast-hub: `AGENTS.md` profile.
- sn-infra: `AGENTS.md`, `.agents/docs/*`, `plan-cr`, `inspect`.
- No migrated repo may reference this plan file.
