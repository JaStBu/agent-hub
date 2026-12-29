# ADR-0004: Pipeline harness: OpenCode V2 via `opencode run`

- Status: Accepted
- Date: 2026-12-27

## Context

The issue and PR pipeline needs a headless agent harness in GitHub Actions. It must use OpenRouter with our own key, reuse the hub skills, choose a model per role, report cost per run and offer per-role permissions.

## Decision

Run OpenCode V2 (`@opencode/cli`) with `opencode run` in the reusable workflow. It supports OpenRouter natively, reads `AGENTS.md`, `~/.config/opencode/AGENTS.md` and `~/.agents/skills`, and reports cost in its JSON output.

## Alternatives considered

- **gh-aw:** no OpenRouter support; its OpenCode engine is experimental and pinned to 2.0.x.
- **Copilot CLI BYOK:** works without a subscription, but has no per-step cost in its output and fewer permission controls in non-interactive mode.
- **Claude Code:** its OpenRouter support covers Anthropic models only.
- **The OpenCode GitHub action:** documented for V1 only.

## Consequences

- `@opencode/cli` is pinned in `tools.json` and updated by Renovate.
- The CLI flags, JSON events and permission semantics are verified against the pinned version (see [pipeline](../pipeline.md)); a version bump must re-verify them.
- The report parser ignores unknown event types.
