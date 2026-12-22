---
name: context-checkup
description: 'Audit what auto-loads into an agent session (instructions, AGENTS.md, skill and agent descriptions, MCP servers) for Copilot and OpenCode, estimate tokens per item and suggest lean, reversible fixes. Use for "context checkup", "why is my context so big", "Kontext prüfen", "Token-Verbrauch senken".'
disable-model-invocation: true
license: MIT
metadata:
  version: "1.4-hub.1"
  upstream: "eai-org/agent-toolkit@87d5834 skills/context-checkup v1.4"
---

# Context checkup

## Repository context

1. Read the repo's entry file (`AGENTS.md`, else `CLAUDE.md` or `.github/copilot-instructions.md`) and its `## Agent profile` section, if any. Repo rules override this skill's defaults.
2. If `.agents/docs/skills/context-checkup.md` exists, read it and apply it as an extension of this skill.
3. No profile (foreign repo): derive commands and conventions from README, CONTRIBUTING, manifests and CI config. Do not add hub conventions (profile, `.agents/docs`, plan folders) to such a repo unless the user asks.

Find what loads **automatically** into the session's context at startup, quantify it, and propose
**reversible** trims ranked by payoff — shrink the startup context by cutting what isn't worth its
tokens. Read-only — measure and recommend; change files or settings only on explicit approval.

## Mental model (spend attention top-down)

Cost hierarchy, biggest first:

1. **MCP tool schemas** — large, but **deferred** when the harness uses tool search or virtual
   tools. Only a problem if all schemas load up front.
2. **Always-on text** — every always-on instruction file (`AGENTS.md`, `.github/copilot-instructions.md`,
   instructions with `applyTo: "**"`, OpenCode `instructions`) and every **skill and custom-agent
   description**: each available one loads every session, except skills flagged
   `disable-model-invocation: true` (manual-only; the description does not load).
3. **MCP server instructions** — load per enabled server at startup; a chatty preamble can dwarf its
   tool names.
4. **MCP tool names** — about 10 tokens each. Cheap; 30 names ≈ 300 tokens isn't worth a
   recommendation.

Rules:

- **Measure, never guess** — count each source with `wc -c` and convert with **tokens ≈ characters
  / 4**; state that rule once in the table header. When the harness shows a context breakdown
  (VS Code's context-window indicator or Chat Debug view, Copilot CLI `/context`), ask the user to
  paste it and use its numbers as the baseline; estimate only what it does not break down.
- **Rank by tokens saved × reversibility.**
- Distinguish **auto-loaded** from **lazy-linked**: docs that `AGENTS.md` only links are not loaded;
  don't flag them. `applyTo`-scoped instructions load only for matching files.
- Tool-name counts, the skills and agents lists, and tool-search status come from the **session
  itself** (its system context), not from disk — read them from your own context.

## Checklist

`p` is the workspace root; see *Useful probes*. Map an item to its equivalent, or ask, when the
harness differs.

**0. Tool search first.** MCP tools listed as deferred (names only, loaded on demand) means on;
full schemas from the start means off, and every "names are cheap" conclusion flips.

**1. Copilot (VS Code, CLI) always-on files:**

- user level: `~/.copilot/copilot-instructions.md`, `~/.copilot/instructions/**` (only files with
  `applyTo: "**"` or no scope)
- repo: `AGENTS.md` at the root (+ nested ones when nested AGENTS.md support is on),
  `.github/copilot-instructions.md`, `.github/instructions/**` with `applyTo: "**"`
- any files added through VS Code settings (`chat.instructionsFilesLocations`)

**2. OpenCode always-on files:** `~/.config/opencode/AGENTS.md`, the repo `AGENTS.md`, and every
file or glob in `instructions` of `~/.config/opencode/opencode.json(c)` and `$p/opencode.json(c)`.

Optional, only when the user also runs them: Claude Code (`~/.claude/CLAUDE.md`, `CLAUDE.md`) and
Codex (`~/.codex/AGENTS.md`).

**3. Descriptions (often the largest unexamined chunk).** Skills from `~/.agents/skills`,
`~/.copilot/skills`, `~/.config/opencode/skills`, `$p/.agents/skills`, `$p/.github/skills`,
`$p/.opencode/skills`; custom agents from `~/.copilot/agents`, `$p/.github/agents`. Count each
`description`. Many rarely used entries = standing cost; a skill found in two folders counts twice.
The agent-hub budget is 3500 characters for all hub descriptions.

**4. MCP servers.** From `$p/.vscode/mcp.json`, the user's VS Code `mcp.json` (macOS
`~/Library/Application Support/Code/User/mcp.json`, Linux `~/.config/Code/User/mcp.json`) and the
`mcp` key of `opencode.json(c)`: list enabled servers, count tool **names** per server, note any
server with long **instructions**, and flag servers irrelevant to the user's work.

## Output

A short sizes table (source → ≈ tokens → auto-loaded? → relevant to the user's work?), then a
prioritized action list. For each action give the exact file or setting edit, the rough savings,
and how to reverse it (prefer per-session toggles). Skip anything under a few hundred tokens unless
asked to be exhaustive. Name the skill that performs each fix when available: a fat entry file →
`/agentify-repo` (slimming into docs); a verbose doc → `/compact-docs-writer`; stale or duplicated
docs → `/docs-audit`. Then ask before editing.

## Useful probes

```bash
p=$PWD
# always-on instruction files (characters; tokens ≈ chars / 4)
wc -c ~/.copilot/copilot-instructions.md ~/.config/opencode/AGENTS.md \
  "$p/AGENTS.md" "$p/.github/copilot-instructions.md" 2>/dev/null
find -L ~/.copilot/instructions "$p/.github/instructions" -name '*.instructions.md' \
  -exec grep -l 'applyTo: *["'\'']\*\*["'\'']' {} + 2>/dev/null | xargs wc -c 2>/dev/null
find "$p" -name AGENTS.md -not -path '*/node_modules/*' -not -path '*/.git/*' 2>/dev/null
# skill and agent descriptions: characters per description line
for f in ~/.agents/skills/*/SKILL.md ~/.copilot/skills/*/SKILL.md ~/.config/opencode/skills/*/SKILL.md \
  "$p"/.agents/skills/*/SKILL.md "$p"/.github/skills/*/SKILL.md "$p"/.opencode/skills/*/SKILL.md \
  ~/.copilot/agents/*.agent.md "$p"/.github/agents/*.agent.md; do
  [ -f "$f" ] && printf '%6d %s\n' "$(grep -m1 '^description:' "$f" | wc -c)" "$f"
done
# MCP and OpenCode config
cat "$p/.vscode/mcp.json" "$HOME/Library/Application Support/Code/User/mcp.json" \
  ~/.config/Code/User/mcp.json ~/.config/opencode/opencode.json* "$p"/opencode.json* 2>/dev/null
```
