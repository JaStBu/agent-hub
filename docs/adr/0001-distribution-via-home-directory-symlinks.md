# ADR-0001: Distribution via home-directory symlinks

- Status: Accepted
- Date: 2026-12-22

## Context

The hub must work in every repo, including foreign repos and repos outside `~/Code`, in VS Code with GitHub Copilot Chat and in OpenCode. Generic skills must therefore not be copied into repos. Updates must reach all repos at once.

## Decision

Clone agent-hub anywhere and run `scripts/install.sh`. It creates idempotent per-item symlinks into the home directory (`~/.agents/skills/<name>`, `~/.copilot/instructions/`, `~/.copilot/agents/`, `~/.config/opencode/AGENTS.md`). It never overwrites foreign files. `git pull` then updates every repo.

## Alternatives considered

- **VS Code agent plugin** (`plugin.json`, "Install Plugin from Source"). Plugins are disabled by default, work only in VS Code/Copilot (not in OpenCode) and prefix skill names. May be revisited later.
- **Side-by-side install of `eai-org/agent-toolkit`.** It would cost about 32 skill descriptions in every session, bring overlapping plan and review skills with conflicting conventions, and change agent behaviour on every upstream pull without review. See [ADR-0003](0003-vendoring-policy.md).
- **Copies per repo.** They drift, and foreign repos would receive agent files they did not ask for.

## Consequences

- One `git pull` updates all repos; the hub is our own code, so there is no third-party supply-chain risk.
- Skill discovery in `~/.agents/skills` differs by harness. The installer therefore has an opt-in `copilot-skills` target; the local verification result is recorded in the README.
- The installer must never touch foreign files or links pointing outside the hub.
