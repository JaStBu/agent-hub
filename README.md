# agent-hub

Generic agent skills, role agents and personal rules, installed once into the home directory and reused in every repo. Repos add only repo-local knowledge. Works with VS Code + GitHub Copilot Chat (Copilot harness) and OpenCode. MIT licensed.

Design and contracts: [docs/concept.md](docs/concept.md). Issue and PR pipeline: [docs/pipeline.md](docs/pipeline.md). Daily workflow: [docs/workflow.md](docs/workflow.md). Decisions: [docs/adr/](docs/adr/).

## Layer model

| Layer | Location | Content |
|---|---|---|
| L0 Personal rules | `instructions/` | precedence, code beats docs, git safety, language, self-improve trigger |
| L1 Generic skills | `skills/` | plan, implement, review, research, ADR, docs, self-improve |
| L1a Role agents | `agents/copilot/`, `agents/opencode/` | `planner`, `implementer`, `reviewer`; `lessons` (OpenCode only) |
| L2 Repo index | repo `AGENTS.md` | purpose, hard rules, `## Agent profile`, docs index |
| L3–L5 | repo `docs/`, `.agents/docs/skills/`, `.agents/skills/` | repo docs, skill extensions, repo-only skills |

## Installation

```sh
git clone https://github.com/JaStBu/agent-hub.git   # anywhere
agent-hub/scripts/install.sh --dry-run               # preview
agent-hub/scripts/install.sh                         # create the links
```

- Only symlinks are created; foreign files and links pointing elsewhere are skipped, never overwritten. A second run reports `changed=0`.
- Targets (`--targets`, default `agents,copilot,opencode`): `agents` → `~/.agents/skills/<name>`; `copilot` → `~/.copilot/instructions/` and `~/.copilot/agents/`; `opencode` → `~/.config/opencode/AGENTS.md` and `~/.config/opencode/agents/`; `copilot-skills` (opt-in) → `~/.copilot/skills/<name>`.
- Update with `git pull`. Remove with `scripts/install.sh --uninstall`, which deletes only links into this hub.
- Reload VS Code afterwards and start a new chat.
- **Verified (2026-12-22, VS Code Copilot agent mode):** with the default targets each skill is listed exactly once, in `~/Code` repos and in a folder outside them. The L0 instructions apply and the three agents are selectable. `copilot-skills` is therefore not needed. OpenCode was not tested.

## Pipeline

A reusable workflow runs the same skills on issues and pull requests: add `ai:plan` to an issue, discuss the plan in the draft PR, then add `ai:implement`. A second model reviews; you merge.

- Caller: copy [templates/workflows/agent.yml](templates/workflows/agent.yml); it uses `agent.yml@v1`.
- Setup (GitHub App, secrets), labels, costs and troubleshooting: [docs/pipeline.md](docs/pipeline.md).

## Releases

Run **Actions → release → Run workflow** on `main` and choose the bump (`major`, `minor`, default `patch`). Only the repository owner can release. The run commits `chore: release vX.Y.Z`, creates the tag `vX.Y.Z` and moves `vX` in one atomic push. Access model: [ADR-0007](docs/adr/0007-release-access-control.md).

One-time setup (repository owner, web UI):

1. Create a GitHub App (e.g. `agent-hub-release`): webhook off; repository permission **Contents: read and write** only; install it on `agent-hub` only. Do not reuse the pipeline app, which would let pipeline jobs bypass the rules on `main`.
2. Create the environment `release`: deployment branches **Selected** → `main`; no required reviewers; variable `RELEASE_APP_CLIENT_ID`; secret `RELEASE_APP_PRIVATE_KEY` (the whole `.pem` file; delete the file afterwards).
3. Split the branch ruleset. First create a new ruleset on the default branch with the pull request and required status check rules (same settings as now); bypass list: the release app (**Always**) plus the current bypass entries of `default_branch`. Then remove these two rules from `default_branch`, which keeps the deletion and non-fast-forward rules and must not list the app.
4. Create a tag ruleset on `v*`: restrict creations, updates and deletions; bypass list: the release app and **Repository admin**.

## Using the hub in a repo

- **Index:** copy [templates/AGENTS.md](templates/AGENTS.md) and fill in the `## Agent profile`: `Checks`, `Plans`, optional `Architecture`, `ADRs`, `Content language`.
- **Extensions:** repo-specific additions to a hub skill go into `.agents/docs/skills/<skill>.md` ([template](templates/skill-extension.md)); the skill reads it automatically.
- **Repo skills** live in `.agents/skills/` and must not reuse a hub skill's name.
- **Existing repo:** `/agentify-repo` audits it and converges it step by step.
- **Foreign repos:** skills work without a profile (they derive conventions from README, manifests and CI) and never add hub files unasked.

## Skills

- `plan-feature`: requirements to a plan file (create or revise).
- `implement-plan`: execute a plan phase by phase with checks and a report.
- `review-changes`: fresh-context review of a diff against plan and rules.
- `web-research`: sourced, read-only research with confidence levels.
- `write-adr`: create or supersede an architecture decision record.
- `docs-audit`: find stale agent docs and leftover plans.
- `self-improve`: turn a correction into a lesson in the right layer, after confirmation.
- `compact-docs-writer`: rewrite docs for token economy without losing rules.
- `context-checkup`: measure what auto-loads into a session.
- `agentify-repo`: converge a repo to the layer model.

## Checks

```sh
python3 skills/docs-audit/scripts/check_agent_setup.py --hub .          # hub: budgets, names, links, notices, pipeline config
python3 skills/docs-audit/scripts/check_agent_setup.py --repo <path>    # a repo: AGENTS.md, profile, repo skills
uv run pytest && uvx --from git+https://github.com/JaStBu/sast-hub@v1 sast-hub run
```

## License

[MIT](LICENSE). Vendored skills from `eai-org/agent-toolkit` (MIT) are listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
