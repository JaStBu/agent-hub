---
name: docs-audit
description: 'Audit agent docs for drift: run the layer-model checker, verify claims in AGENTS.md and linked docs against the working tree, and flag leftover plan files. Use for "audit the docs", "check AGENTS.md", "are the docs stale", "Doku prüfen", "Doku-Audit". Read-only until fixes are confirmed. Run monthly.'
argument-hint: 'Repo root to audit (default: the workspace root)'
license: MIT
---

# Docs audit

## Repository context

1. Read the repo's entry file (`AGENTS.md`, else `CLAUDE.md` or `.github/copilot-instructions.md`) and its `## Agent profile` section, if any. Repo rules override this skill's defaults.
2. If `.agents/docs/skills/docs-audit.md` exists, read it and apply it as an extension of this skill.
3. No profile (foreign repo): derive commands and conventions from README, CONTRIBUTING, manifests and CI config. Do not add hub conventions (profile, `.agents/docs`, plan folders) to such a repo unless the user asks.

Stale instructions are the main failure mode of agent docs: agents follow a stale doc over the actual code. This skill finds such drift. **Read-only until the user confirms fixes.**

## Procedure

1. **Mechanical check.** Run the checker from this skill's folder:

   ```bash
   python3 <this skill's folder>/scripts/check_agent_setup.py --repo <root>
   ```

   Resolve the folder with `python3 -c 'import os,sys;print(os.path.realpath(sys.argv[1]))' <path to this SKILL.md>`, because the skill is usually a symlink. Report every ERROR and WARN. In a foreign repo without a profile, missing-profile errors are expected; mention them but do not propose adding a profile unless asked.
2. **Claim check.** For `AGENTS.md` and each doc it links, extract checkable claims and verify them against the working tree:
   - paths and file names: the file or folder exists
   - commands and script names: defined in a manifest (`pyproject.toml`, `package.json`, `Makefile`, …), in CI config, or present as a script
   - versions: match the lock file, manifest or CI pin
   - config keys, environment variables, workflow and job names: present where the doc says
   - profile `Checks`: each command exists and matches CI
3. **Leftover plans.** Files under the profile `Plans` path (default `docs/plans/`) on the default branch are leftovers: plans are deleted before merge. Flag each one.
4. **Report** one table, ordered by severity (wrong rule > broken command > broken path > cosmetic):

   | # | doc:line | claim | reality | proposed fix |
   |---|---|---|---|---|

   Then list checker findings not covered by the table, and claims you could not verify (and why).
5. **Fix after confirmation only.** Ask which rows to apply. Then edit in compact style: keep every rule, remove filler, prefer bullets, follow the `compact-docs-writer` skill if available. Re-run the checker afterwards.
6. **Lessons.** If the same kind of drift recurs (e.g. commands renamed without doc updates), offer the `self-improve` skill with that lesson.

## Rules

- Code and current configuration beat docs. Never "fix" code to match a doc.
- Do not delete docs or plans without explicit confirmation.
- Do not touch git history; leftover plans are removed in a normal commit.
