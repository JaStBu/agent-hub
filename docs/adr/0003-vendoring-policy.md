# ADR-0003: Vendoring policy

- Status: Accepted
- Date: 2026-12-22

## Context

Several useful skills (`self-improve`, `compact-docs-writer`, `context-checkup`, `fresh-eyes-review`, `agentify-project`) exist upstream in `eai-org/agent-toolkit` (MIT). They need adapting to the layer model and to Copilot and OpenCode as primary harnesses.

## Decision

Vendor the skills into this repo:

- Pin the upstream commit. Record it in `metadata.upstream` of each skill and in `THIRD_PARTY_NOTICES.md` together with the upstream license text.
- Adapt freely to the layer model; keep `metadata.version` as the upstream version plus a `-hub.N` suffix.
- Update only by manual diff against the pinned upstream commit, then bump the pin.

## Alternatives considered

- **Install the toolkit side by side.** Costs many always-loaded descriptions, overlaps with own skills and changes behaviour on every upstream pull. See [ADR-0001](0001-distribution-via-home-directory-symlinks.md).
- **Git submodule.** Brings the whole toolkit and its conventions, and does not allow adaptation.

## Consequences

- No unreviewed upstream changes reach agent behaviour.
- Upstream improvements need a manual diff.
- The checker enforces that every skill with `metadata.upstream` is listed in `THIRD_PARTY_NOTICES.md`.
