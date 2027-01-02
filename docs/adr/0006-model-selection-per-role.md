# ADR-0006: Model selection per role

- Status: Accepted
- Date: 2026-12-27

## Context

Planning, implementing and reviewing need different trade-offs between quality and cost. Repos and single runs need overrides, but a PR branch must not choose its own model.

## Decision

Resolve the model per role (`planner`, `implementer`, `reviewer`, `lessons`) in this order, later entries win:

1. hub `config/models.json`
2. repo `.agents/agent-hub.json`, key `models`, read from the **default branch**
3. caller input `models` (JSON)
4. dispatch input `model` (only for the role of the dispatched task)

Every value must match `^openrouter/[a-z0-9._-]+/[a-z0-9._:-]+(#[a-z0-9_-]+)?$`.

Defaults:

| Role | Model |
|---|---|
| planner | `openrouter/anthropic/claude-opus-5.6` |
| implementer | `openrouter/deepseek/deepseek-v4.1-flash-1214` |
| reviewer | `openrouter/openai/gpt-6.2-sol` |
| lessons | `openrouter/anthropic/claude-opus-5.6` |

The reviewer uses a different model family than the implementer, so it does not share the implementer's blind spots.

## Alternatives considered

- **Read the repo override from the PR branch:** the agent or a PR could raise cost or weaken the reviewer.
- **One model for all roles:** either too expensive for implementation or too weak for planning and review.

## Consequences

- A model removed from OpenRouter makes the agent job fail with a clear error; update `config/models.json`.
- Overrides in a repo take effect only after they reach the default branch.
