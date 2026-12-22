---
name: agentify-repo
description: 'Converge a repo to the agent-hub layer model: lean AGENTS.md with Agent profile, docs with read-when hooks, .agents/skills, skill extensions, plan convention, prompt files migrated. Audit, menu, apply behind approval gates; re-runnable as an audit. Use for "agentify this repo", "set up AGENTS.md", "Repo agentifizieren".'
argument-hint: '[audit] [path]'
disable-model-invocation: true
license: MIT
metadata:
  version: "0.5-hub.1"
  upstream: "eai-org/agent-toolkit@87d5834 skills/agentify-project v0.5"
---

# Agentify repo

## Repository context

1. Read the repo's entry file (`AGENTS.md`, else `CLAUDE.md` or `.github/copilot-instructions.md`) and its `## Agent profile` section, if any. Repo rules override this skill's defaults.
2. If `.agents/docs/skills/agentify-repo.md` exists, read it and apply it as an extension of this skill.
3. No profile (foreign repo): derive commands and conventions from README, CONTRIBUTING, manifests and CI config. Do not add hub conventions (profile, `.agents/docs`, plan folders) to such a repo unless the user asks.

Converge a repo — greenfield or half-way there — toward the layer-model structure in
[references/target-structure.md](references/target-structure.md) (read it before the audit), so
every harness shares one lean, progressively disclosed setup and the generic hub skills plug in
through the Agent profile. Re-running converges further and reports drift.

**Foreign repos:** run only on the user's explicit request for that repo; this skill is the "unless
asked" exception to the context block's rule 3.

Invocation: `/agentify-repo [audit] [path]`

- `audit` — run step 1 only, print the findings and what a full run would change, modify nothing.
- `path` — target a subdirectory instead of the repo root (see *Monorepos*).

## Principles

- **Ask, don't enforce**: prefer asking — all options shown, one recommended — over enforcing a
  choice, except for obvious easy wins (e.g. clear progressive-disclosure moves). Questions
  answerable from the codebase go to the codebase.
- One approval gate per destructive or bulk change; show diffs or proposals before applying;
  nothing happens behind the user's back. Never commit — suggest reviewing the diff and leave
  committing to the user (or the repo rules).
- Harness specifics come from [references/harness-matrix.md](references/harness-matrix.md) — read
  it whenever harness detection or a harness's specifics are needed.

## 1. Audit (read-only)

- Detect each target-structure area's state, and which harnesses are in use by their traces
  (matrix).
- Warn — never block — if the git working tree is dirty, so the user can commit first and keep the
  restructure reviewable as an isolated diff.
- Run the mechanical checker: `python3 <checker> --repo <root>`, where `<checker>` is the sibling
  skill's `../docs-audit/scripts/check_agent_setup.py`, resolved from this skill's real location
  (`python3 -c 'import os,sys;print(os.path.realpath(sys.argv[1]))' <path to this SKILL.md>`). If
  it is not found, skip it with a note.
- Detect nested entry files (monorepo packages).
- Diff duplicated entry files (`.github/copilot-instructions.md`, `CLAUDE.md`) against `AGENTS.md`;
  divergence becomes a re-sync or pointer menu item.
- Check every path and link in the entry files resolves; a dead one is a menu item (fix or drop).
- List `.github/prompts/*.prompt.md` (deprecated) and repo skills in `.agents/skills`,
  `.github/skills`, `.claude/skills`, `.opencode/skills`: their description lengths (max 400
  characters) and any name or content overlap with a hub skill (list the hub skills from the
  installed skill folders, e.g. `~/.agents/skills`).
- Record always-on line counts (entry files, unscoped instruction files): menu annotations now,
  before-figure for `/context-checkup` later.

Done when every target-structure area has a detected state and every harness trace found is
accounted for.

## 2. Menu

Multi-select over the applicable change areas only — entry file, Agent profile, slimming into
docs, prompt-file migration, skills (relocate, dedupe against the hub, shorten descriptions),
skill extensions, plan convention, gitignore hygiene, README pointer — each annotated with audit
findings (e.g. "`.github/copilot-instructions.md`, 120 lines, no AGENTS.md → entry file +
slimming"). **"All" is the first and recommended option.** Report already-converged areas ✓ and
omit them from the choices. Every area is independently skippable.

## 3. Execute — live, step by step

Apply each accepted area immediately, behind its approval gate — no migration-plan artifact.
Suggested order: entry file → profile → slimming/docs → prompts → skills → extensions → plans →
gitignore → README.

**Entry file.** `AGENTS.md` ends canonical, built on the skeleton in target-structure §1. The
content of **all** existing entry files (`CLAUDE.md`, `.github/copilot-instructions.md`, …) feeds
the slimming mapping. Afterwards each other entry file is deleted, or reduced to a pointer only
where a detected harness needs it (matrix). Greenfield: minimal seed from README and manifests —
one-liner, **verified** check commands, profile; deep doc generation is out of scope, the structure
grows later via `/self-improve`.

**Agent profile.** Fill the keys (target-structure §2) from verified sources: `Checks` from CI and
manifests (run them once if cheap), `Architecture` and `ADRs` only if such docs exist.

**Slimming (mapping-first).** Draft one full mapping: each block → stays / moves to existing doc X /
new doc Y, applying the keep-vs-extract test (target-structure §1); where a block's relevance is
verifiable from the codebase, check the code instead of asking. Present the mapping with obvious
calls pre-decided; walk **only doubtful blocks** as individual questions, each with a
recommendation; one approval gate before any edit. Write extracted docs compact from birth via
`compact-docs-writer`. Each extracted doc gets a plain-link index entry in `AGENTS.md` with its
"read when …" hook.

**Prompt files.** Migrate each `.github/prompts/*.prompt.md`: if it mirrors a hub skill (e.g. a
plan prompt → `plan-feature`), keep only its repo-specific points as a skill extension
(target-structure §4) and delete the prompt; otherwise convert it into a repo skill
(target-structure §3). Show the mapping and the diff first.

**Skills.** Move real skill dirs to `.agents/skills/<name>/`. A repo skill that duplicates a hub
skill: show a diff of the two, move repo-specific content into a skill extension, and remove the
repo skill only after confirmation. Rename any repo skill whose name collides with a hub skill.
Shorten descriptions to at most 400 characters, keeping the key trigger phrases. Leave symlinks
pointing outside the repo (personal installs) untouched and report them.

**Plans.** Set the profile key `Plans` (default `docs/plans/<slug>.md`). Plans are committed on
the feature branch and deleted before merge; do not gitignore them. Old plan conventions in docs
(`PLAN_*.md`, `.agents/plans`) are updated to match.

**Gitignore.** Only per-harness artifact entries from the matrix, for detected harnesses. Show the
proposed block as a diff; apply on approval.

**README pointer.** Optional: one line in README pointing contributors to `AGENTS.md`.

Done when every selected area is applied or explicitly skipped by the user.

## 4. Verify (mechanical)

Rerun the checker (step 1) and fix every ERROR; every `AGENTS.md` reference resolves; `AGENTS.md`
is at most 60 lines (target 40); no repo skill shares a hub skill's name; `git check-ignore`
confirms each new ignore entry; pointer entry files match the matrix. Close with a short
converged-state report of what changed; after a slimming, state the hook test: give a fresh
session a task that needs one extracted doc and check it opens it; a miss means a weak "read when …"
hook, fixed via `/self-improve`.

## 5. Close

Suggest, each only when applicable: `/context-checkup` to measure what now auto-loads (the audit's
line counts are the before-figure), and `/docs-audit` monthly for drift.

## Monorepos

Full treatment targets the repo root. Nested entry files are offered only a cheap mechanical pass
(lean nested `AGENTS.md`, links resolve); defer nested slimming to a re-run with that subdirectory
as the `path` argument. A `path` run covers that directory's entry-file and slimming areas only;
profile, skills, gitignore and README pointer stay root-level.
