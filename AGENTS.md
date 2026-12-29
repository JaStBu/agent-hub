# agent-hub

Generic agent skills, role agents and personal instructions, installed once into the home directory and reused in every repo. See [docs/concept.md](docs/concept.md).

## Rules

- Budgets: skill description ≤ 400 chars, all descriptions together ≤ 3500 chars, `SKILL.md` ≤ 500 lines, L0 instructions ≤ 25 body lines.
- Every hub skill starts with the `## Repository context` block (see the concept). Keep it identical apart from `<skill>`.
- Vendored skills keep `metadata.upstream` and an entry in `THIRD_PARTY_NOTICES.md`.
- No absolute user paths (`/Users/...`), no secrets, no private repo knowledge. Content is English.
- Standard library only for scripts; Python 3.9+ and bash 3.2 compatible.
- Run the checker after every change to skills, agents, instructions or templates.

## Agent profile

- Checks: `uv run pytest`; `uvx --from git+https://github.com/JaStBu/sast-hub@v1 sast-hub run`; `python3 skills/docs-audit/scripts/check_agent_setup.py --hub .`; `uvx --from shellcheck-py shellcheck scripts/*.sh skills/*/scripts/*.sh`; `uvx --from actionlint-py actionlint`; `uvx --from actionlint-py actionlint templates/workflows/*.yml`
- Plans: `docs/plans/<slug>.md`
- Architecture: `docs/concept.md`
- ADRs: `docs/adr/` (template `docs/adr/template.md`)
- Content language: English

## Docs

- [docs/concept.md](docs/concept.md): read before changing layers, contracts or the skill list.
- [docs/adr/](docs/adr/): read before reversing a design decision.
