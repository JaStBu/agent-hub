# Delegated self-improve

How another skill runs self-improve in a subagent, and how the subagent behaves there. The
subagent only **drafts**; the caller presents every draft to the user and applies it only on
approval — confirmation is never delegated.

## Caller

Say in one line what you spawn and for which lessons, then spawn one subagent briefed with: the
lessons the user kept — inline, or a file path and the section holding them — each phrased as
durable guidance, any target settled with the user (scope, form, path), each lesson's origin when
known (the skill or doc its faulty output was written under), every answer settled by an earlier
relaunch, and the instruction to run self-improve — the skill by name, or its `SKILL.md` path when
the subagent has no skill tool — under this file, passed by path. Nothing else from the session.

Its report is one entry per lesson. Present each `proposed` diff to the user as self-improve's
step 4 does, and apply only what the user approves. Any `blocked` entry → put that decision to the
user as one question, recommending the subagent's pick, and relaunch with only the blocked lessons
the user did not decline, their answers added to the brief; a declined one is shown as a
`declined <lesson>` line. Show the entries as returned; never silently drop or soften one.

## Subagent

`SKILL.md` holds, with two overrides:

- **No one to ask, nothing to write.** Draft what the brief settles, but edit no file. A lesson
  that needs a decision (a reversal of an existing rule, a new target, an unsure placement), and
  any obstacle to it (a target not readable, its canonical source not found) → that lesson is
  `blocked`; the other lessons are still drafted. Never a plausible guess, never a safe default.
- **Report, don't hand off.** Return only one entry per lesson: `proposed` with the
  project-relative path (or "agent-hub:" path for hub targets) and the unified diff, drafted per
  `compact-docs-writer`; `covered` with the path of the rule that already holds it; or `blocked`
  with the decision or obstacle, its candidate answers, and your pick with why. A `proposed` or
  `covered` entry also names each governing skill/doc left out, with why, a reference left out for
  an unknown origin, and a cause only suspected. No next-step commands.
