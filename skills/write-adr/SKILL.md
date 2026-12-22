---
name: write-adr
description: 'Create a new architecture decision record (ADR) from the repo template, or supersede an existing one. Use for "write an ADR", "record this decision", "supersede ADR-0003", "ADR schreiben", "Entscheidung dokumentieren". Never reverses a decision silently.'
argument-hint: 'Decision to record, or the ADR number to supersede and why'
license: MIT
---

# Write an ADR

## Repository context

1. Read the repo's entry file (`AGENTS.md`, else `CLAUDE.md` or `.github/copilot-instructions.md`) and its `## Agent profile` section, if any. Repo rules override this skill's defaults.
2. If `.agents/docs/skills/write-adr.md` exists, read it and apply it as an extension of this skill.
3. No profile (foreign repo): derive commands and conventions from README, CONTRIBUTING, manifests and CI config. Do not add hub conventions (profile, `.agents/docs`, plan folders) to such a repo unless the user asks.

## Location and template

- **Folder:** the profile key `ADRs`; else the first existing of `docs/adr`, `docs/decisions`, `adr`. If none exists, ask before creating `docs/adr/`.
- **Template:** the folder's `template.md`; else [assets/adr-template.md](assets/adr-template.md).
- **Number:** the next free zero-padded 4-digit number in the folder. **File name:** `NNNN-<kebab-title>.md`.
- Read the existing ADRs that touch the same topic before writing.

## Content

Fill the template. Keep each section short:

- **Context**: the problem or constraint that forces a decision.
- **Decision**: what was decided, concretely.
- **Alternatives considered**: each with the reason it was rejected.
- **Consequences**: what becomes easier or harder, and which rules future changes must follow.

Status `Proposed` unless the user says the decision is made (`Accepted`). Date: today (YYYY-MM-DD). Write in the repo's content language.

## Superseding

- Never silently reverse or rewrite an accepted decision. Write a new ADR that supersedes it and explains why.
- Set the old ADR's status to `Superseded by ADR-NNNN`, linking the new one. Change nothing else in the old ADR.
- In the new ADR's context, link the superseded ADR.

## Index and references

- If a doc links ADRs as an index (e.g. `docs/README.md`, `docs/adr/README.md`), add the new ADR there and mark superseded ones.
- If `AGENTS.md` or the architecture doc names the superseded ADR as a rule, update the reference.

## Output

Reply with the new file path, the status, and every other file changed.
