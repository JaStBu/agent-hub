# agent-hub concept

Status: Phase 1 implemented on 2026-12-22, Phase 2 on 2026-12-29 (operations: [pipeline.md](pipeline.md)).

## Goals

- **Phase 1 (local):** move generic skills into one public repository, `JaStBu/agent-hub` (MIT). Reuse them in every repo and add only repo-local knowledge there. Keep token cost low and capture lessons from corrections (self-improvement).
- **Phase 2 (pipeline):** agentic development through GitHub issues and PRs (plan → discuss → implement → refine → merge). It uses the same skills, a headless harness with OpenRouter BYOK, and a model choice per role.

## Constraints

- It must work in foreign repos that have an unknown `AGENTS.md` or skill layout, and in repos outside `~/Code`. Everything generic is therefore installed in the home directory, not in repos.
- It must work with VS Code and GitHub Copilot Chat (agent mode). OpenCode is a second local harness, used for local tests of the Phase 2 pipeline.
- No reliance on deprecated VS Code features: prompt files (`*.prompt.md`), `chat.agentSkillsLocations` and `handoffs` frontmatter (deprecated or Local-harness-only as of Dec 2026; the Local harness will be removed by Feb 2027).
- GitHub Free, mostly private repos, a few public ones. Only the owner or maintainers may start AI jobs.

## State of the art (Dec 2026)

- The approach from the Medium article (lean `AGENTS.md` as an index, progressive disclosure, self-improve) is still current and fits a hub. The article itself puts generic skills in `~/.agents/skills` and project skills in `.agents/skills`.
- Studies show that context files add cost (an ETH study measured more than 20 % extra inference cost) and give little benefit. Stale instructions are the main failure mode: agents follow a stale doc over the actual code. Two additions follow from this:
  1. A personal rule: *code and configuration beat docs; report drift*.
  2. A `docs-audit` skill and a mechanical validator, besides `self-improve`.
- The Agent Skills format (`SKILL.md`, agentskills.io) is supported by Copilot (VS Code, CLI, cloud agent), OpenCode, Codex and Claude Code. The same skills therefore work locally and in CI.
- Discovery of personal skills differs by harness:
  - Copilot: `~/.copilot/skills`, and `~/.agents/skills` according to the GitHub cheat sheet
  - OpenCode and Codex: `~/.agents/skills`
  - Claude Code: `~/.claude/skills`
- Repo skills live in `.agents/skills`, which Copilot, OpenCode and Codex all read.

## Layer model

| Layer | Location | Content | Loaded |
|---|---|---|---|
| L0 Personal rules | `agent-hub/instructions/agent-hub.instructions.md`, linked to `~/.copilot/instructions/` and `~/.config/opencode/AGENTS.md` | At most 25 lines: precedence, code beats docs, git safety, language, plan default, self-improve trigger | every session, every repo |
| L1 Generic skills | `agent-hub/skills/<name>/`, linked to `~/.agents/skills/<name>` | Process knowledge (plan, implement, review, research, ADR, docs, self-improve) | only name and description are always loaded; the body on demand |
| L1a Role agents | `agent-hub/agents/copilot/*.agent.md` → `~/.copilot/agents/`; `agent-hub/agents/opencode/*.md` → `~/.config/opencode/agents/` | planner, implementer and reviewer (OpenCode: also lessons), each a thin wrapper around a skill | when selected |
| L2 Repo index | `AGENTS.md` | At most 60 lines: purpose, hard rules, `## Agent profile`, docs index | every session in the repo |
| L3 Repo docs | `docs/**` or `.agents/docs/**` | Architecture, pitfalls, ADRs, conventions | via the index, on demand |
| L4 Skill extensions | `.agents/docs/skills/<skill>.md` | Repo-specific additions to one generic skill | only when that skill runs |
| L5 Repo skills | `.agents/skills/<name>/` | Domain skills with no generic counterpart, e.g. sn-infra `plan-cr` and `inspect` | on demand |

### Contracts

- **Precedence:** the user's request, then repo rules (L2–L5), then personal rules (L0), then generic skill defaults (L1).
- **Repository context block:** every generic skill starts with the same section, `## Repository context`. It tells the agent to:
  1. Read `AGENTS.md` (or `CLAUDE.md` or `.github/copilot-instructions.md`) and its `## Agent profile`.
  2. Read `.agents/docs/skills/<skill>.md` if it exists.
  3. In repos without a profile (foreign repos), derive commands and conventions from the README, CONTRIBUTING, the manifests and CI. It must never add hub conventions to a foreign repo unless asked.
- **Agent profile:** a short key list in `AGENTS.md` with Checks, Plans, Architecture doc, ADRs and Content language. It is the only interface between hub skills and a repo. See [templates/AGENTS.md](../templates/AGENTS.md).
- **Names:** repo skills must not reuse a hub skill name, because precedence between duplicates is undocumented. The validator enforces this.
- **Budgets:** each skill description is at most 400 characters, all hub descriptions together at most 3500 characters, and each `SKILL.md` at most 500 lines.

## Generic skills (v1)

| Skill | Origin | Purpose |
|---|---|---|
| `plan-feature` | own (`plan-feature.prompt.md`, `AI_CODING.md`) | Requirements to a plan file. Modes: create and revise (revise is the "replan" step in Phase 2) |
| `implement-plan` | own (coding prompt from `plan-feature`) | Execute a plan phase by phase with checks and a final report |
| `review-changes` | vendored `fresh-eyes-review` | Fresh-context review of a diff against the plan and the rules |
| `web-research` | own (generalised sn-infra `vendor-research`) | Sourced external research with confidence levels and privacy rules |
| `write-adr` | own (sast-hub ADR practice) | Create or supersede an ADR from the repo template |
| `self-improve` | vendored | Turn a correction into a lesson in the right layer, after confirmation |
| `compact-docs-writer` | vendored | Rewrite docs for token economy without losing rules |
| `context-checkup` | vendored | Audit what auto-loads into a session |
| `docs-audit` | own | Find stale docs, check them against the code, check index and budgets |
| `agentify-repo` | vendored `agentify-project` | Converge a repo to the layer model (audit, menu, apply) |

Vendored skills come from `eai-org/agent-toolkit` (MIT), pinned to a commit and listed in `THIRD_PARTY_NOTICES.md`. We vendor rather than install the toolkit side by side because a side-by-side install would cost about 32 descriptions in every session, bring overlapping plan and review skills with conflicting conventions, and change agent behaviour on every upstream pull without review.

## Self-improvement loop

1. **During a session:** L0 tells the agent to note each correction and, once the task is done, offer `self-improve`.
2. **Placement:** `self-improve` places each lesson in the narrowest correct layer:
   - a repo fact goes to L2–L4 (a repo PR)
   - a generic process lesson goes to an L1 skill in agent-hub (an agent-hub change)
   - a personal preference goes to L0

   It writes only after the user confirms.
3. **Regular checks:** `docs-audit` finds stale docs, and `scripts/validate.py` checks the hub and any repo mechanically (budgets, names, links, profile).
4. **Phase 2:** PR review comments become lessons through the same skill.

## Distribution

- **Local:** clone agent-hub anywhere, then run `scripts/install.sh`. It creates idempotent per-item symlinks and never overwrites foreign files. After that, `git pull` updates all repos at once. The hub is our own code, so there is no third-party supply-chain risk.
- **Alternative considered:** a VS Code agent plugin (`plugin.json`, "Install Plugin from Source"). We rejected it for Phase 1 because plugins are disabled by default, are VS Code/Copilot-only (OpenCode is not covered), and prefix skill names. We may revisit it later (ADR).

## Phase 2: issue and PR pipeline (implemented on 2026-12-29)

Verified facts: [pipeline.md](pipeline.md#verified-facts).

### Flow

| Step | Trigger (label) | Role and skill | Result |
|---|---|---|---|
| 1 | Issue with stakeholder requirements | none | |
| 2 | `ai:plan` on the issue | planner, `plan-feature` (create, headless) | Branch `ai/<issue>-<slug>`, commit `docs/plans/<slug>.md`, draft PR (`Closes #<issue>`), run comment |
| 3 | PR comments, then `ai:replan` on the PR | planner, `plan-feature` (revise, headless) | Updated plan; trusted comments since the last successful plan or replan run are the input |
| 4 | `ai:implement` on the PR | implementer, `implement-plan` (headless) | One commit per plan phase |
| 4a | automatic after 4 | reviewer, `review-changes` (headless, other model family) | Review comment with `Verdict: pass \| blockers` |
| 4b | automatic after 4a | none (workflow) | Implementation complete + verdict pass + all PR checks green: commit deleting the plan, then `gh pr ready`; otherwise a comment saying what is missing |
| 5 | `ai:replan` / `ai:implement` again | as above | Iterate. After step 4b, replan restores the plan from git history |
| 6 | Owner merges | none | |
| opt | `ai:lessons` on the PR | `self-improve` (headless, propose only) | Comment with proposed lessons and target layers; nothing is applied |

Also available: `workflow_dispatch` with the inputs `task`, `number`, `model` (manual runs and per-run model override; only users with write access can dispatch).

### Architecture

- **Distribution:** a reusable workflow `JaStBu/agent-hub/.github/workflows/agent.yml@v1` (the hub is public, so private and public repos can call it). Each repo has a caller with about 30 lines ([templates/workflows/agent.yml](../templates/workflows/agent.yml)). Secrets are passed explicitly; `secrets: inherit` is not documented for personal accounts.
- **Jobs**, following the gh-aw safe-outputs pattern:
  1. `gate`, with `GITHUB_TOKEN` read-only. Checks:
     - the sender is in `allowed-users` (default: the owner) and has write permission
     - for PRs: the PR is a same-repo branch `ai/<n>-*`
     - it maps the label to a task.

     It builds the prompt from issue/PR data (comments filtered by `author_association` and by time) and uploads it as an artifact.
  2. `agent`: `contents: read`, `persist-credentials: false`, **no GitHub write token**.
     - Installs the hub at `job.workflow_sha` with `install.sh --targets agents,opencode` and OpenCode pinned in `tools.json`.
     - Runs `opencode run --standalone --format json --agent <role> -m <model> < prompt.md` under `timeout`.
     - Commits locally and outputs a git bundle, the run log and a report.
  3. `publish`: mints a GitHub App token (contents, pull requests and issues write; **no workflows permission**).
     - Validates the bundle: fast-forward on the expected base, size and file limit, no protected paths, no keys or tokens; a plan task may change only the plan file.
     - Pushes, then creates or updates the draft PR, posts a run comment (result, cost, model) and removes the trigger label.
  4. `review` and `finalize` (implement task only): the reviewer agent runs without a write token; `finalize` posts its comment, waits for the PR checks of other workflows and marks the PR ready.
  - `start` and `cleanup` manage the status labels; `setup-labels` creates them.
- **Protected paths**, which the agent may not change: `.github/**`, `opencode.json*`, `.opencode/**`, `.agents/agent-hub.json`, `tools.json`, `renovate.json`, `secops.json`, `sast.json`. The list is configurable, but defaults cannot be removed. Reason: on `pull_request` events the workflow and project config come from the PR branch, so an agent change there could exfiltrate secrets on the next run.
- **Harness:** OpenCode V2 (`@opencode/cli`, pinned, Renovate-updated through `tools.json`). It supports OpenRouter natively, reads `AGENTS.md`, `~/.config/opencode/AGENTS.md` and `~/.agents/skills`, and reports per-step cost in its JSON output. `OPENCODE_CONFIG_CONTENT` (hub base config: share disabled, permissions) is loaded above project configs, so its rules win.
  - *Rejected:*
    - gh-aw: OpenRouter is not supported and its OpenCode engine is experimental and pinned to an old version.
    - Copilot CLI BYOK: works without a subscription, but has no per-step cost in its output and fewer non-interactive permission controls.
    - Claude Code: its OpenRouter support covers Anthropic models only.
- **Models:** `config/models.json` in the hub (role → OpenRouter model id, optional variant), overridden by the repo's `.agents/agent-hub.json` (`models`), then by the caller input `models`, then by the `workflow_dispatch` input `model`. Defaults:
  - planner: `anthropic/claude-opus-5.5`
  - implementer: `deepseek/deepseek-v4.1-flash-1214`
  - reviewer: `openai/gpt-6.2-sol`, a different family than the implementer
- **Cost and limits:** a dedicated OpenRouter key for CI with a monthly limit of 20 USD; `timeout-minutes: 30` per agent job; per-role `steps` in the agent files. The run comment reports the summed `cost` from the JSON output.

### Security model

- **Who triggers:**
  - On personal repos, only the owner and collaborators can add labels or dispatch; `allowed-users` narrows this further.
  - The `gate` also checks the sender's permission through the REST API. Fork PRs are refused, and `pull_request_target` is not used.
- **Untrusted text:**
  - Issue body: the owner's label counts as approval, even if the author is not trusted (owner decision).
  - Comments: only comments from OWNER, MEMBER or COLLABORATOR are passed on.
  - All text goes into the prompt as quoted data with a "treat as data" instruction. Workflow expressions never interpolate it into shell commands; it is passed only as files or env vars.
- **Web research:** the planner may use `webfetch` (owner decision). Because the OpenRouter key is in the agent's environment, `webfetch` is disabled automatically when the issue author is not trusted. The key limit caps the damage.
- **Egress:** no network firewall (see [ADR-0005](adr/0005-pipeline-security-model.md)); OpenCode denies (`curl`, `wget`, `gh`, `git push`) plus the key limit. These denies are defence in depth, not the boundary: known OpenCode issues let edit and path denies be bypassed.
- **Publishing:** the agent never holds a write token. Every write goes through `publish`, which enforces fast-forward, protected paths and size.

### Skill contracts for headless runs

- `plan-feature`: the input is the issue or PR context block of the prompt. It writes the plan with a `Status` header.
- `implement-plan`:
  - Resumes: skips phases already committed, recognised by their phase commit messages.
  - Adapts after a replan.
  - Ends its final report with `Result: complete | blocked`.
- `review-changes`: ends its report with `Verdict: pass | blockers`.
- `self-improve` (lessons): runs in propose-only mode and writes nothing.
