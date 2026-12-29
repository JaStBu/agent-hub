---
name: implement-plan
description: 'Execute an implementation plan file phase by phase with checks after each phase and a final report. Use for "implement the plan", "execute docs/plans/<slug>.md", "Plan umsetzen", "Plan implementieren". The plan is binding; deviations only if infeasible and justified. Works headless (stops and reports at blocking points).'
argument-hint: 'Path of the plan file, e.g. docs/plans/version-flag.md'
license: MIT
---

# Implement a plan

## Repository context

1. Read the repo's entry file (`AGENTS.md`, else `CLAUDE.md` or `.github/copilot-instructions.md`) and its `## Agent profile` section, if any. Repo rules override this skill's defaults.
2. If `.agents/docs/skills/implement-plan.md` exists, read it and apply it as an extension of this skill.
3. No profile (foreign repo): derive commands and conventions from README, CONTRIBUTING, manifests and CI config. Do not add hub conventions (profile, `.agents/docs`, plan folders) to such a repo unless the user asks.

## Before you start

- Read the plan completely, then the `Architecture` doc from the profile and the README.
- Read each file completely before changing it. Rely on its current content, not on line numbers or quotes in the plan.
- Check the plan's `Status` line:
  - `ready`: proceed.
  - anything else: in interactive mode, ask whether to proceed; in headless mode, stop and report.
- **Headless** (the request says `headless`/`non-interactive`, or `AGENT_HUB_HEADLESS=1` is set): never ask. At any blocking point, stop and report.

## Resume

- If commits naming plan phases already exist on the branch (`git log <default>..HEAD`), start at the first phase without one.
- If the plan changed after those commits (replan), compare the plan with the code and adapt; a deviation from the old plan is not a deviation.

## Rules

- **The plan is binding.** Deviate only if a step is technically infeasible, and justify every deviation in the final report.
- Change only the files the plan lists. Install no dependencies the plan does not list.
- No git writes beyond the commits below (no branch changes, no push) unless the plan or the user says so.
- Never commit on the default branch: if it is checked out, switch to the branch the plan names, else ask (headless: stop and report).
- Headless: the pipeline has already checked out the target branch, so committing on it is allowed.
- Leave no temporary files behind.
- Never weaken, skip or delete tests to make them pass.
- If the code contradicts the plan or the docs, follow the code, say so, and note it in the report.

## Procedure

1. Create one todo per plan phase; keep it updated (`in_progress` before, `done` after).
2. Per phase: make the changes, then run the phase's checks; once they pass, commit the phase (message names it). On failure, analyse and fix the cause, at most 3 attempts per error. If still failing, stop and report (interactive: ask how to proceed).
3. After the last phase: run every command from the profile `Checks` (else the plan's *Verification* commands) and each verification step. Manual steps: list them for the user.
4. Apply the plan's *Documentation impact*: update the `Architecture` doc, README and other named docs so they describe the resulting behaviour, self-contained.
5. **Reference search:** search the repo for the plan's file name (e.g. `version-flag.md`), excluding the plan itself. Remove every reference in code, comments, tests, configuration and docs. Do not delete the plan file; it is removed before merge.
6. Commit the changes from steps 3–5.

## Final report

Reply with these sections:

1. **Changes per phase**: files, functions and commit hash.
2. **Checks**: each command with its result, including the test count.
3. **Verification**: the result of each step; manual steps marked as pending for the user.
4. **Reference search**: command and result (expected: no matches outside the plan).
5. **Deviations**: each with justification, or "no deviations".
6. **Open issues**: anything unresolved or blocking.
7. **Self-improve**: if the user corrected you during the session, offer the `self-improve` skill once and list the lessons.

End the report with the last line `Result: complete` (all phases done and checks green) or `Result: blocked` (reason under *Open issues*).
