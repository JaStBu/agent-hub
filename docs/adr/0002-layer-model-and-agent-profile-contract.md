# ADR-0002: Layer model and agent profile contract

- Status: Accepted
- Date: 2026-12-22

## Context

Context files add inference cost and go stale; agents then follow a stale doc over the actual code. Generic knowledge must be separated from repo knowledge, and the hub needs a narrow interface to repos it does not control.

## Decision

- Six layers: L0 personal rules, L1 generic skills (with L1a role agents), L2 repo index (`AGENTS.md`), L3 repo docs, L4 skill extensions (`.agents/docs/skills/<skill>.md`), L5 repo skills (`.agents/skills`). See [concept](../concept.md).
- Precedence: user request, repo rules (L2–L5), personal rules (L0), generic skill defaults (L1).
- The `## Agent profile` section in `AGENTS.md` (`Checks`, `Plans`, `Architecture`, `ADRs`, `Content language`) is the only interface between hub skills and a repo.
- Every hub skill starts with the same `## Repository context` block. Without a profile (foreign repo), skills derive conventions from README, manifests and CI and add no hub conventions.
- Repo skills must not reuse hub skill names; budgets are enforced by `check_agent_setup.py`.

## Alternatives considered

- **Repo-specific copies of generic skills.** They drift apart.
- **No contract; skills guess per repo.** Unreliable, and expensive in tokens.
- **A profile in a separate file.** One more file to load; `AGENTS.md` is read in every session anyway.

## Consequences

- Repos change only `AGENTS.md` and optional extension files to adopt the hub.
- Contract changes (keys, block text, budgets) require updating skills, templates and the checker together.
- Docs can still drift; `docs-audit` and the checker mitigate this.
