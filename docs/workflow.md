# Workflow: plan, implement, review

Short guideline for feature development with GitHub Copilot in VS Code (Copilot harness) or OpenCode, using separate chats for planning, implementing and reviewing. The generic skills come from agent-hub; the repo supplies only its [Agent profile](concept.md#contracts).

## Steps

1. **Plan:** open a new agent-mode chat and run `/plan-feature <feature>`, or select the `planner` agent. The plan is saved at the profile's `Plans` path (default `docs/plans/<slug>.md`) with `Status: draft | needs-input | ready`.
2. **Review the plan:** read it and correct it, or ask the planner to revise it (`/plan-feature <plan path> <feedback>`). This is the most important human checkpoint, because errors are cheapest to fix here. Commit the plan so the implementation forms a reviewable diff.
3. **Implement:** open a **new** chat and run `/implement-plan <plan path>`, or select the `implementer` agent. Confirm terminal commands when asked; read the final report, inspect the diff and run the checks yourself.
4. **Review the change:** run `/review-changes` or select the `reviewer` agent in a new chat. A different model family than the implementer gives the most independent review.
5. **Finish:** move lasting information into the `Architecture` doc or the README, and delete the plan file in the same PR (git history keeps it).
6. **Learn:** after corrections, run `/self-improve`. Run `/docs-audit` monthly.

## Principles

- **Separate chats:** one chat per role. The plan file is the only handover; anything not in the plan or the repo does not exist for the implementer. This keeps contexts small and forces a complete, reviewable plan.
- **Stable rules live in the repo index:** tooling setup, check commands, language and protected paths belong in `AGENTS.md` and its Agent profile, not in feature prompts.
- **One feature per plan:** split large features so each session stays reviewable.
- **Living overview:** the `Architecture` doc describes what was actually built; the implementer updates it after each feature.
- **Delete plans:** Copilot searches the workspace and may treat an old plan as current fact (outdated names, superseded decisions). Plans are committed on the feature branch and removed before merge.
- **Headless:** `plan-feature` and `implement-plan` also run without a user (`headless` in the request or `AGENT_HUB_HEADLESS=1`): the planner writes open questions into the plan and stops with `Status: needs-input`; the implementer stops and reports at blocking points.

## Pipeline variant

The same steps run on GitHub: `ai:plan` on an issue (plan), PR comments and `ai:replan` (review the plan), `ai:implement` (implement and review by a second model), then you read the diff and merge. `ai:lessons` replaces `/self-improve` with proposals in a comment. Delete-before-merge of the plan is automatic. See [pipeline.md](pipeline.md).

