# Harness matrix

What agentify-repo knows about each harness. Rows marked *verify* are re-checked against the
harness's current official docs before use; inconclusive research means ask — never guess.

| Harness | Detection traces | Entry file(s) read | Project skills dir | Gitignore entries |
|---|---|---|---|---|
| GitHub Copilot (VS Code, CLI, cloud agent) | `.github/copilot-instructions.md`, `.github/instructions/`, `.github/prompts/`, `.github/agents/`, `.vscode/mcp.json` | `AGENTS.md` (root; nested when enabled), `.github/copilot-instructions.md`, `.github/instructions/*.instructions.md` (by `applyTo`) | `.agents/skills/`, `.github/skills/` (also `.claude/skills/`) | none |
| OpenCode | `opencode.json(c)`, `.opencode/` | `AGENTS.md`, files listed in `instructions` of `opencode.json(c)` | `.agents/skills/`, `.opencode/skills/` (also `.claude/skills/`) | none |
| Claude Code (optional, *verify*) | `CLAUDE.md`, `.claude/` | `AGENTS.md` in current versions unless a `CLAUDE.md` exists, then `CLAUDE.md` only (use `@AGENTS.md` as its sole content) | `.claude/skills/` | `.claude/settings.local.json`, `CLAUDE.local.md` |
| Codex (optional, *verify*) | none unique | `AGENTS.md` | `.agents/skills/` | none |

## Rules

- `AGENTS.md` is harness-neutral — never treat it as a trace.
- Copilot and OpenCode read `AGENTS.md` and `.agents/skills/` natively: no pointer files and no
  skill symlinks are needed for them.
- A pointer entry file (e.g. `CLAUDE.md` with `@AGENTS.md`) is created only for a harness with
  real traces or named by the user; never scaffold files for absent harnesses.
- Personal (user-level) locations are the hub installer's job, not the repo's: `~/.agents/skills`,
  `~/.copilot/instructions`, `~/.copilot/agents`, `~/.config/opencode/AGENTS.md`.
- Other harnesses (Cursor `.cursorrules`/`.cursor/`, Gemini `GEMINI.md`, Windsurf, Cline): research
  their entry-file and include mechanism at runtime when detected, confirm with the user, then
  convert their entry file into a pointer or duplicate.
