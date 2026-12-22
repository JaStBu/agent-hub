---
name: web-research
description: 'Research external facts on the internet with ranked sources, applicability checks and confidence levels. Use when the repo cannot answer and the answer depends on vendor docs, specs, release notes, known bugs, compatibility, limits or prices, e.g. "research", "look up", "does X support Y", "recherchiere", "nachschlagen". Read-only; never puts secrets into queries.'
argument-hint: 'Question about an external fact, including product, model and version if known'
license: MIT
---

# Web research

## Repository context

1. Read the repo's entry file (`AGENTS.md`, else `CLAUDE.md` or `.github/copilot-instructions.md`) and its `## Agent profile` section, if any. Repo rules override this skill's defaults.
2. If `.agents/docs/skills/web-research.md` exists, read it and apply it as an extension of this skill.
3. No profile (foreign repo): derive commands and conventions from README, CONTRIBUTING, manifests and CI config. Do not add hub conventions (profile, `.agents/docs`, plan folders) to such a repo unless the user asks.

Answers factual questions the repository cannot answer, from authoritative sources, mapped to the exact products and versions in use.

## Invocation

- **Directly** by the user (`/web-research <question>`).
- **From other skills or agents:** run it in a **subagent**, one research question per subagent, independent questions in parallel. Pass the question, the exact product/model and version if known, and the instruction to follow this skill. The subagent returns only the *Output format*.

## Constraints

- **Read-only:** do not edit, create or delete files; do not run commands against real systems.
- **Repository first:** check the repo docs before researching. External facts describe general capabilities; they never override the documented situation in the repo.
- **Privacy:** never put secrets or identifying details into queries or URLs: passwords, tokens, keys, IP addresses, hostnames, domains, serial numbers, MAC addresses, customer or contract numbers, personal names. Use product names and generic terms only.
- Do not present community posts, forums or AI-generated summaries as confirmed facts; label them.
- Do not extrapolate from a similar model or version without saying so explicitly.
- Answer only the given question; report adjacent findings briefly if they affect it.

## Procedure

1. **Pin down the subject:** exact vendor, product, model, hardware revision and version, from the repo if documented. If the version is unknown, say so and research the current release; the caller may ask the user.
2. **Search authoritative sources first**, in this order:
   1. Official documentation: docs, knowledge base, datasheets, specs, release notes, compatibility lists.
   2. Official vendor staff answers (vendor community, issue trackers).
   3. Reputable third-party reviews, tests or articles.
   4. Community forums: only as a hint or to detect known bugs.
3. **Check applicability:** model, revision, version, region and the date of the source. Prefer the most recent official statement; note if behaviour changed across versions.
4. **Cross-check** important facts with a second independent source when possible. If sources contradict each other, report both.
5. **Map to the repo:** state what the finding means for the documented setup, without claiming the real configuration has changed.

## Output format

1. **Question**: restated, with the exact product and version researched.
2. **Answer**: short and direct (yes / no / depends on …).
3. **Findings**:

   | # | Fact | Applies to (model / version) | Source (URL) | Source type | Retrieved |
   |---|---|---|---|---|---|

   *Source type*: `official doc`, `datasheet`, `release notes`, `vendor staff`, `third-party`, `community`. *Retrieved*: today's date (YYYY-MM-DD).
4. **Confidence**: `high` (official, matching model and version), `medium` (official but version or model unclear, or third-party only), `low` (community only or extrapolated). One sentence why.
5. **Implications**: bullets referencing the affected repo files, if any.
6. **Open points**: what could not be verified and how the user can verify it read-only.
