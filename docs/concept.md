# agent-hub concept

Status: draft, 2026-12-22. Phase 1 is planned in detail in [plans/phase-1.md](plans/phase-1.md). Phase 2 is only an outline and will be refined after Phase 1.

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
| L1a Role agents | `agent-hub/agents/copilot/*.agent.md`, linked to `~/.copilot/agents/` | planner, implementer and reviewer with a model preference, each a thin wrapper around a skill | when selected |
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

## Phase 2 outline (to be refined)

- **Trigger:** each repo has a thin caller workflow, either a reusable workflow `JaStBu/agent-hub/.github/workflows/agent.yml@v1` (possible because agent-hub is public) or a copied template.
  - Labels on issues and PRs: `ai:plan`, `ai:implement`, `ai:replan`. On personal-account repos only the owner and collaborators can add labels.
  - Extra gates: the actor must equal the repo owner or have admin/maintain/write permission (REST check), and `author_association` is checked for comment commands.
  - No `pull_request_target`, no fork PRs.
- **Flow:**
  1. The issue carries the stakeholder requirements.
  2. `ai:plan` creates the branch `ai/<issue>-<slug>`, adds `docs/plans/<slug>.md` and opens a draft PR that links the issue.
  3. Human discussion happens in PR comments; `ai:replan` revises the plan (`plan-feature` in revise mode).
  4. `ai:implement` runs `implement-plan` on the PR branch.
  5. CI and review run; humans iterate with `ai:replan` or `ai:implement`.
  6. The PR is marked ready, and the owner merges.
- **Harness:** OpenCode `opencode run`, pinned version, called directly rather than through the GitHub action, whose V1 action may not work with OpenCode V2. It has native OpenRouter support (`OPENROUTER_API_KEY`), sets a model per agent, and reads `.agents/skills`, `~/.agents/skills` and `AGENTS.md`. The alternative is Copilot CLI with BYOK (OpenRouter, Responses API); its licensing and billing for personal accounts are unverified.
- **Models:** a role-to-model map in `agent-hub/config/models.yml`, overridable per repo in `.agents/models.yml` and per run (label or input).
- **Tokens:** a GitHub App installation token (repo-scoped, short-lived) instead of `GITHUB_TOKEN`, so pushes and PRs trigger CI. The OpenRouter key is set only on the agent step, with `persist-credentials: false`.
- **Headless behaviour:** skills must already handle the case "the user cannot be asked". `plan-feature` writes open questions into the plan and stops; `implement-plan` stops at blocking points and reports. This is part of Phase 1.
