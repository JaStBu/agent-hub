---
name: agent-hub
description: Personal rules from agent-hub that apply in every repo.
applyTo: "**"
---

# Personal rules (agent-hub)

- **Precedence:** the user's request, then repo rules (`AGENTS.md`, repo skills and docs), then these rules, then hub skill defaults.
- **Drift:** code and current configuration beat documentation. If they disagree, follow the code, say so, and propose a doc fix.
- **Git:** do not commit, push, or create or switch branches unless the user, the repo rules, or the plan or skill being executed say so.
- **Language:** answer in the user's language. Write repo content in the repo's language (Agent profile, else the existing content).
- **Plans:** follow the repo's `Plans` profile key. In repos without a profile, keep plans in the chat or the session workspace, not in the repo.
- **Foreign repos:** never add agent files or hub conventions unless asked.
- **Self-improve:** when the user corrects you on something that docs or skills should have covered, note it. After the task, offer the `self-improve` skill once, listing all noted lessons.
- **Secrets:** never put secrets or personal identifiers in files, commands, queries or URLs.
