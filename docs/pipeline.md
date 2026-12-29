# Issue and PR pipeline

A reusable GitHub Actions workflow runs a label-triggered agent (OpenCode, OpenRouter) that plans, implements and reviews changes on issues and pull requests. Design: [concept](concept.md#phase-2-issue-and-pr-pipeline-implemented-on-2026-12-29).

## Flow

1. Write an issue with the requirements and add `ai:plan`. A draft PR with the plan file appears (branch `ai/<issue>-<slug>`).
2. Read the plan. To change it, comment on the PR and add `ai:replan`.
3. Add `ai:implement`. The agent commits per plan phase, a second model reviews, and the workflow waits for the PR checks.
4. If everything is green, the plan file is removed and the PR is marked ready. Otherwise a comment says what is missing.
5. Merge the PR yourself. `ai:lessons` on a PR proposes lessons from your review comments.

## Tasks and labels

| Label | Dispatch task | Target | Role | Result |
|---|---|---|---|---|
| `ai:plan` | `plan` | open issue without an AI PR | planner | plan file, draft PR |
| `ai:replan` | `replan` | open `ai/<n>-*` PR | planner | updated plan; a ready PR becomes a draft again |
| `ai:implement` | `implement` | open `ai/<n>-*` PR with plan `Status: ready` | implementer, then reviewer | commits, review, ready or "Not ready to merge" |
| none | `review` | open `ai/<n>-*` PR | reviewer | comment only |
| `ai:lessons` | `lessons` | `ai/<n>-*` PR, also closed | lessons | comment only |
| none | `setup-labels` | repo | none | creates the labels |

Status labels set by the pipeline: `ai:running`, `ai:needs-input`, `ai:blocked`, `ai:failed`. The trigger label is removed after every run.

Which comments the agent reads: only those of OWNER, MEMBER and COLLABORATOR, never bots. `replan` reads comments since the last successful plan or replan run; `lessons` since the last lessons run. Findings of the AI review are bot comments, so quote the points you want changed in your own comment.

## Caller inputs

| Input | Default | Meaning |
|---|---|---|
| `app-client-id` | required | Client ID of the GitHub App |
| `models` | `''` | JSON `{"<role>": "openrouter/<vendor>/<model>"}` |
| `allowed-users` | repo owner | who may start runs (comma-separated); write permission is required in any case |
| `allow-web` | `true` | the planner may use `webfetch` if the issue author is trusted |
| `protected-paths` | `''` | extra globs the agent must not change |
| `setup` | `uv sync --locked` if `uv.lock` exists | script run before the agent |
| `timeout-minutes` | `30` | per agent job |
| `checks-timeout-minutes` | `20` | how long `finalize` waits for PR checks |
| `runs-on` | `ubuntu-latest` | runner |

Secrets: `OPENROUTER_API_KEY`, `AGENT_APP_PRIVATE_KEY`, optional `SETUP_TOKEN`. The caller needs `contents`, `issues`, `pull-requests`, `checks` and `statuses` read.

## Models

Roles and defaults are in [config/models.json](../config/models.json). Later entries win: hub defaults, `.agents/agent-hub.json` (`models`) on the **default branch**, caller input `models`, dispatch input `model` (only for the role of that task). Reasons: [ADR-0006](adr/0006-model-selection-per-role.md).

## Costs

Each run comment shows model, tokens and cost. Values from a pilot on a small repo (one run each, USD): plan 0.15–0.21, replan 0.18, implement 0.002–0.003, review 0.05–0.09, lessons 0.17. The plan, lessons and review models dominate. The monthly limit of the CI key is the hard cap; the OpenRouter dashboard can lag behind the run comments.

## Security model

- Agent jobs have no GitHub write token; separate jobs validate and publish with an app token without *Workflows* permission.
- Nothing is published if the change touches a protected path (`.github/**`, `opencode.json(c)`, `.opencode/**`, `.agents/agent-hub.json`, `tools.json`, `renovate.json`, `secops.json`, `sast.json`, plus `protected-paths`), exceeds 200 files or 20 MB, contains a key or token, or does not build on the expected commit.
- There is no network firewall. Web access and the OpenRouter key are in the same environment for trusted planner runs.

Details and accepted risks: [ADR-0005](adr/0005-pipeline-security-model.md).

## Troubleshooting

| Symptom | Cause and action |
|---|---|
| No run after adding a label | The caller must be on the default branch; only the four trigger labels start runs. A PR with merge conflicts gets no `pull_request` run: resolve them, or dispatch. |
| "refused" comment | The message names the reason: user not allowed, wrong target (issue or PR), fork, branch not `ai/<n>-*`, open AI PR already exists, `Plans` key is not a path pattern, invalid model. |
| `ai:needs-input` | The plan has open questions. Answer them in a PR comment and add `ai:replan`. |
| `ai:blocked` | See the comment: plan not `ready`, review blockers, failed or pending checks, incomplete implementation, refused publish (protected path), or the branch moved during the run. Private repos on GitHub Free have no draft PRs, so a planned PR carries this label until it is ready. |
| `ai:failed` | Open the run log. Typical: setup script failed, time limit, model not available on OpenRouter, missing secret. |
| A check stays failed after a re-run | A new check suite on the same commit does not replace the old failure. Push a commit, e.g. merge the default branch into the PR branch. |
| A third-party check fails on the caller's `uses:` ref | Some tools cannot parse refs that contain `/`. Use a tag (`@v1`) or a commit SHA. |
| Agent wants to change `.github/**` | It only proposes it in the run comment; apply it yourself. |

## Setup

Once per account:

1. **GitHub App:** Settings → Developer settings → GitHub Apps → *New GitHub App*.
   - Name of your choice (e.g. `<account>-agent`), any homepage URL.
   - Webhook: clear *Active*.
   - Repository permissions: *Contents*, *Issues* and *Pull requests* read and write (*Metadata* read is implied). **Never grant *Workflows*.**
   - Installable *Only on this account*.
2. On the app page, note the **Client ID** and *Generate a private key* (downloads a `.pem` file).
3. *Install App* → your account → *Only select repositories* → the repos that use the pipeline.
4. **OpenRouter:** create a key used only for CI, with a credit limit (20 USD) that resets monthly.

Per repository:

5. Settings → Secrets and variables → Actions:
   - secret `AGENT_APP_PRIVATE_KEY`: the whole content of the `.pem` file (delete the file afterwards)
   - secret `OPENROUTER_API_KEY`: the CI key
   - variable `AGENT_APP_CLIENT_ID`: the Client ID
6. Settings → Actions → General:
   - fork pull request workflows: *Require approval for all external contributors*
   - workflow permissions: *Read repository contents and packages permissions*
7. Add an `AGENTS.md` with an [Agent profile](concept.md#contracts) (`Plans` must be a path pattern) and copy [templates/workflows/agent.yml](../templates/workflows/agent.yml) to `.github/workflows/agent.yml`.
   - If the checks need extra tools, pass a `setup` script. It replaces the default `uv sync --locked`. A read token for private tools goes into the secret `SETUP_TOKEN`, which only the setup script sees.
8. Merge to the default branch, then Actions → *agent* → *Run workflow* with task `setup-labels`.

## Verified facts

Checked on 2026-12-27 and in the pilot until 2026-12-29 against OpenCode `@opencode/cli` 2.6.7 (docs, `--help` of a local install and source tag `v2.6.7`) and current GitHub docs.

| Fact | Source |
|---|---|
| `opencode run` supports `--standalone`, `--format json`, `--agent`, `-m provider/model#variant`, `--title`, `--auto`; without a message argument the prompt is read from stdin. | <https://opencode.ai/docs/cli/commands/> |
| Exit code 0 on success, 1 on a failed run (`error` event). `timeout` yields 124. | source `packages/cli/src/run/` |
| JSON lines `{type, timestamp, sessionID, …}` with `step_start`, `step_finish` (`part.cost`, `part.tokens`), `text` (`part.text`, `part.messageID`), `tool_use`, `retry`, `background_wait`, `error`. Only the root session is emitted, so subagent cost is missing. | source `packages/cli/src/run/noninteractive.ts` |
| Agent files: `description`, `mode`, `model`, `steps`, `permissions`; global directory `~/.config/opencode/agents/`. | <https://opencode.ai/docs/agents/> |
| `permissions` is an ordered list of `{action, resource, effect}`; the last match wins; `*` also matches `/`. Actions include `shell`, `edit`, `webfetch`, `websearch`, `subagent`, `skill`, `external_directory`. `~`/`$HOME` expand only for path actions. Agent rules are appended after global rules. | <https://opencode.ai/docs/permissions/> |
| `OPENCODE_CONFIG_CONTENT` overrides project configs; only managed settings are higher. | source `packages/core/src/config.ts` |
| `share: "disabled"` and `update: "disable"`; `OPENCODE_DISABLE_AUTOUPDATE=1` skips update checks. | <https://opencode.ai/config.json> |
| `providers.openrouter.body` is merged into every request, so `{"provider": {"data_collection": "deny"}}` applies. | <https://opencode.ai/docs/providers/> |
| `@skill` mentions are plain text in `run` mode; the model loads a skill with the `skill` tool. | source `packages/cli/src/run/run.ts` |
| Session titles are generated by an extra model call unless `--title` is set. | source `packages/core/src/session/title.ts` |
| `actions/create-github-app-token` v3 (v3.5.0): inputs `client-id`, `private-key`, `owner`, `repositories`, `permission-*`; outputs `token`, `app-slug`. | <https://github.com/actions/create-github-app-token> |
| `job.workflow_repository` and `job.workflow_sha` identify the reusable workflow's repo and commit. | <https://docs.github.com/en/actions/reference/workflows-and-actions/contexts> |
| `GET /repos/{owner}/{repo}/collaborators/{user}/permission` needs only Metadata read, which every `GITHUB_TOKEN` has. | <https://docs.github.com/en/rest/authentication/permissions-required-for-github-apps> |
| Draft PRs on GitHub Free exist only in public repos; private repos need Team. | <https://github.com/pricing> |
| `gh pr checks` supports `--watch`, `--required`, `--fail-fast`, `--interval`, `--json bucket`. It fails at once when no check is registered yet, and cancelled checks do not fail the exit code. | <https://cli.github.com/manual/gh_pr_checks>, source `pkg/cmd/pr/checks` |
| `gh-aw-firewall` v0.30.3 does not start on `ubuntu-latest` (26.04): `Cannot safely protect host executables through recursive mount`, and `sudo -E` is ignored. | pilot run |
| A reusable workflow referenced as `@<branch/with/slash>` made an SBOM tool produce an invalid document. | pilot run |
