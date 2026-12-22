# Target structure

The converged end state agentify-repo measures against: the agent-hub layer model. Generic
knowledge lives in the hub (installed in the home directory); the repo holds only repo knowledge.

| Layer | Location | Content |
|---|---|---|
| L2 Repo index | `AGENTS.md` | purpose, hard rules, `## Agent profile`, docs index |
| L3 Repo docs | `docs/**` or `.agents/docs/**` | architecture, pitfalls, ADRs, conventions |
| L4 Skill extensions | `.agents/docs/skills/<skill>.md` | repo-specific additions to one hub skill |
| L5 Repo skills | `.agents/skills/<name>/` | domain skills with no hub counterpart |

## 1. AGENTS.md — lean index

At the repo root. At most 60 lines, target 40. Only the irreducible minimum: a one-line purpose,
hard constraints the code cannot reveal (e.g. what must never import what, data that must not be
committed — never a directory tree or architecture overview, which the agent derives and which go
stale), the Agent profile, and the docs index. Keep-vs-extract test per block: *part of that
minimum?* Everything else gets its own doc (L3). Reference docs as **plain markdown links with a
one-line "read when …" hook each**. Never use `@import` syntax: some harnesses load imports at
launch, which defeats progressive disclosure.

Skeleton (comments are removed in the result):

```markdown
<!-- Delete comments; keep under 40 lines. Only write what the code cannot reveal. -->
# <repo name>

<One line: what this repo is and who uses it.>

## Rules

- <constraint the code cannot reveal>

## Agent profile

- Checks: `<command>`; `<command>`      <!-- or `none` -->
- Plans: `docs/plans/<slug>.md`         <!-- or a repo skill that owns planning -->
- Architecture: `<doc path>`            <!-- optional -->
- ADRs: `<folder>`                      <!-- optional -->
- Content language: English             <!-- optional -->

## Docs

- [README.md](README.md): read for setup and usage.
- [<doc>](<path>): read when <situation>.
```

No `CLAUDE.md` by default: Copilot, OpenCode, Codex and current Claude Code read `AGENTS.md`. Keep
a `CLAUDE.md` holding only `@AGENTS.md` when Claude users exist and need it (matrix).

## 2. Agent profile

The only interface between hub skills and the repo. A bullet list of `Key: value`:

| Key | Required | Meaning / default |
|---|---|---|
| `Checks` | yes | `;`-separated commands, or `none` |
| `Plans` | yes | plan file pattern, default `docs/plans/<slug>.md`; may name a repo skill instead |
| `Architecture` | no | living architecture doc, updated after each implementation |
| `ADRs` | no | ADR folder and template |
| `Content language` | no | default English |

Unknown keys are allowed.

## 3. Repo skills (L5)

Canonical dirs at `.agents/skills/<name>/` (read natively by Copilot, OpenCode and Codex). Each
`SKILL.md` has `name` (equal to the folder name, kebab-case) and a `description` of at most 400
characters with concrete trigger phrases, and a body of at most 500 lines. A repo skill must
**never** reuse a hub skill's name: precedence between duplicates is undocumented. A repo skill
that only adds repo specifics to a hub skill becomes an extension (§4) instead.

## 4. Skill extensions (L4)

`.agents/docs/skills/<skill>.md`, where `<skill>` is an existing hub skill. Every hub skill reads
this file automatically when it runs. Skeleton:

```markdown
# <skill> — <repo> extension

This file extends the hub skill `<skill>` for this repo. It only adds or overrides the points listed here.

## Additional rules

- <rule that applies only in this repo>

## Overrides

- <hub default> → <this repo's behaviour>
```

## 5. Docs (L3)

Content-driven — a doc exists only when content exists for it; **never create an empty stub**.
New agent-facing docs default to `.agents/docs/`; existing human docs (`docs/architecture.md`,
`CONTRIBUTING.md`, …) are referenced in place, never moved silently. Confirm locations with the
user.

## 6. Plans

`Plans` profile key, default `docs/plans/<slug>.md`, kebab-case slug of 2–4 words. Plans are
committed on the feature branch so change and plan are reviewed together, and **deleted before
merge** (git history keeps them). Lasting content moves into the `Architecture` doc or README.
Plans on the default branch are leftovers (`docs-audit` flags them).

## 7. Deprecated artifacts

- `.github/prompts/*.prompt.md`: migrate to skills or extensions, then delete.
- `.github/copilot-instructions.md`: merge into `AGENTS.md`; delete, unless a detected harness
  needs it (matrix).
