# ADR-0005: Pipeline security model

- Status: Accepted
- Date: 2026-12-27

## Context

The pipeline runs a model with tools on text from issues and PRs. Anyone can open an issue in a public repo, the agent needs an OpenRouter key, and its changes end up in the repository. Prompt injection must be assumed possible.

## Decision

- **Safe outputs:** agent jobs have `contents: read`, `persist-credentials: false` and no GitHub write token. They output a git bundle and reports. Separate jobs validate (fast-forward on the expected base, size, protected paths, leaked keys) and publish with a GitHub App token. The token is minted only in jobs that never ran an agent, because an agent could tamper with later steps of its own job; these jobs run no code from the target repo.
- **GitHub App without `workflows` permission:** it can never push workflow changes.
- **Protected paths:** `.github/**`, `opencode.json`, `opencode.jsonc`, `.opencode/**`, `.agents/agent-hub.json`, `tools.json`, `renovate.json`, `secops.json`, `sast.json`; callers can add globs, never remove them. On `pull_request` events the workflow and project config come from the PR branch, so an agent change there could exfiltrate secrets on the next run. The publish job enforces this; OpenCode permission denies can be bypassed.
- **Gate checks:** the sender is in `allowed-users` (default: the owner) and has at least write permission; the label matches the target type; PRs are same-repo `ai/<n>-*` branches (no forks, no `pull_request_target`).
- **Untrusted text:** the owner's trigger label approves the issue body, even from an untrusted author. Comments are passed on only from OWNER, MEMBER or COLLABORATOR. All text is fenced data with a "treat as data" instruction and reaches shell steps only through files or env vars.
- **Runner hardening:** on GitHub-hosted runners the agent runs without root, so it cannot read the setup token from the runner's memory. Agent jobs write no Actions cache, because other workflows (e.g. releases) would restore it.
- **Public outputs:** reports, logs and comments are redacted for known key formats, since GitHub masks secrets only in job logs.
- **Web access:** `webfetch` is allowed only for planner tasks, with `allow-web` and a trusted issue author.
- **Cost and time limits:** a dedicated OpenRouter key with a monthly limit, `timeout-minutes` per job and per-role `steps`.
- **Egress:** no network firewall. A spike with `github/gh-aw-firewall` v0.30.3 (2026-12-28, `ubuntu-latest` = 26.04) failed before the agent started: the release binary aborts with `Cannot safely protect host executables through recursive mount`, and `sudo -E` is ignored there. The OpenCode shell denies and the key limit remain. Revisit when a newer release starts on the runner image.

## Alternatives considered

- **Give the agent a write token and rely on branch protection:** a prompt injection could push, comment or change settings with the token.
- **Rely on OpenCode permission denies:** they are defence in depth only, not a boundary.
- **Paid egress tooling (harden-runner for private repos):** out of budget.

## Consequences

- Every new write path needs a publish step with its own validation.
- The key is in the agent environment; web research can exfiltrate it. The trusted-author rule and the key limit bound the damage; this is accepted by the owner.
- An untrusted issue body approved by the owner can still inject instructions; the impact is limited to the PR branch, which the owner reviews before merge.
