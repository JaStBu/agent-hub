---
name: review-changes
description: 'Fresh-eyes review of a changeset (branch, commits or working tree) against its plan and the repo rules, ideally by a fresh-context subagent. Findings by severity with file:line. Read-only. Use for "review my changes", "review the diff", "review against the plan", "Änderungen reviewen", "Code-Review".'
argument-hint: 'Optional: base ref or range, plan file path'
license: MIT
metadata:
  version: "1.5-hub.2"
  upstream: "eai-org/agent-toolkit@87d5834 skills/fresh-eyes-review v1.5"
---

# Review changes

## Repository context

1. Read the repo's entry file (`AGENTS.md`, else `CLAUDE.md` or `.github/copilot-instructions.md`) and its `## Agent profile` section, if any. Repo rules override this skill's defaults.
2. If `.agents/docs/skills/review-changes.md` exists, read it and apply it as an extension of this skill.
3. No profile (foreign repo): derive commands and conventions from README, CONTRIBUTING, manifests and CI config. Do not add hub conventions (profile, `.agents/docs`, plan folders) to such a repo unless the user asks.

A context that produced a change reads its intent, not its text, so same-context review misses what
a fresh reader would catch. The fix is procedural: a reviewer whose context holds only the
artifacts. **Read-only:** never edit project files. For the most independent review, use the
`reviewer` agent, configured with a different model family than the implementer.

## Headless

When the request says `headless`/`non-interactive`, or `AGENT_HUB_HEADLESS=1` is set:

- Review directly in this session: no confirmation, no subagent; the session is fresh, so no same-context flag.
- Review against the plan path and base given in the prompt, with the mandate of step 3.
- The last line is `Verdict: pass` (no **blocker**) or `Verdict: blockers`.

## Workflow

1. **Resolve the inputs.**
   - **Changeset:** whatever the invocation names — a base ref, a branch, a commit, a diff range.
     Default: the branch against its **merge base with the default branch**
     (`git merge-base HEAD origin/<default>`, default from `git ls-remote --symref origin HEAD`),
     plus uncommitted changes (`git diff HEAD` and untracked files). Both empty, or no git → ask
     what to review.
   - **Plan:** the plan file if given (or the single plan under the profile `Plans` path that the
     branch adds). Its goal and acceptance criteria are the intent statement.
   - **Repo rules:** `AGENTS.md`, its profile, and the docs it links for the touched areas.
   Pin the changeset as concretely as the environment allows — a diff or commit range where one
   exists, otherwise the touched files, with their prior state when reconstructable. When this
   session authored the change, never include the session's own reasoning or messages — leaked
   rationale recreates the blindness the fresh context exists to remove. Strip what the change
   deliberately leaves for later, whatever its source: naming it walls off the omissions lens
   below. Done when changeset and intent are pinned down and free of authoring context.
2. **Confirm the prompt.** Assemble the reviewer prompt — changeset, intent, rules, the mandate and
   exclusions below, and any further reviewer instructions the invocation supplies. When the
   invocation named changeset and plan explicitly, nothing was inferred: skip the confirmation.
   Otherwise show the prompt to the user and wait for approval; fold any doubt about an inferred
   changeset into the proposal rather than asking separately. Never show the prompt and then ask
   via a question tool in the same turn — end the turn with the prompt and a plain-text ask, or
   embed the prompt in the question tool.
3. **Spawn one fresh-context reviewer** (a subagent) with the prompt, free to read any surrounding
   project material — except the paths the prompt lists as excluded: any exclusions the invocation
   supplies, plus, when this session authored the change, session-authored files that are not part
   of it (notes, scratch), since a fresh context cannot tell them apart. It writes nothing into the
   project: every run it makes (tests, probes) disables or redirects to scratch space its side
   outputs (coverage, reports, snapshots). Before spawning, create a marker file in scratch space
   and save there the file list (`find <dir> -type f -not -path '*/.git/*'`) of each directory the
   reviewer may run in; afterwards, a listed file now gone was deleted, an unlisted one created, and
   a listed one newer than the marker (`-newer <marker>`) modified.

   **Mandate**, unless the invocation redirects it (e.g. security only):
   - regressions and correctness, including contradictions with surrounding code, repo rules or
     docs — matching surrounding code is not correctness: verify any pattern the change extends is
     itself sound;
   - plan conformance: does the change meet each acceptance criterion and stay within scope; are
     the plan's *Documentation impact* items done and no references to the plan file left;
   - ambiguities a reader without context would trip on;
   - overreach — a restriction the change adds that also blocks harmless cases: name one, and the
     narrower condition that still stops the harm;
   - omissions — what the change should have touched and didn't: an altered contract (file format,
     payload, schema, config or CLI surface) has counterparts that must move with it — templates,
     samples, fixtures, docs. Find those by content, not location. A deferral the submission itself
     states is a claim to test, not scope conceded.

   Tough but grounded, aimed at mistakes that matter: every finding names its `file:line` and a
   concrete failure scenario; style nits, speculation and padding are out of scope, and zero
   findings is a valid outcome. Out of scope bounds what is reported, never what is investigated.
   It returns findings grouped by severity (**blocker**, **major**, **minor**), numbered, and what
   in scope it did not read, by name (or that it read everything).

   If the harness cannot spawn a subagent, run an adversarial pass over the same inputs in the
   main session and **flag the result as same-context (weaker)**. Done when the review ran and each
   directory the reviewer may run in holds nothing the review wrote: created files removed, or
   reported when something else may have written them; modified and deleted ones reported.
4. **Report back.** Relay every finding intact — severity, `file:line` and failure scenario
   included; add your own assessment when useful, but never silently drop or soften a finding.
   What to do with the findings is the user's decision; offer `implement-plan` or a fix only when
   asked.
