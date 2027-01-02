# ADR-0007: Release access control

- Status: Accepted
- Date: 2027-01-02

## Context

The release workflow pushes a version commit and tags to `main`. The ruleset on `main` requires a pull request and the checks `ci` and `sast`, so a push with `GITHUB_TOKEN` is rejected. Only the repository owner may release, without an extra approval click. Any writer can start a `workflow_dispatch` run, and without a tag ruleset can create or move the `v*` tags that callers of the pipeline use.

## Decision

- A dedicated GitHub App (permission: contents only) pushes the release. It is not the pipeline app of [ADR-0005](0005-pipeline-security-model.md).
- The app bypasses only the pull request and status check rules on `main`, not the deletion and non-fast-forward rules.
- Its private key exists only as a secret of the environment `release`, deployable from `main` only. The token is minted after the version bump and limited to `contents: write`; `GITHUB_TOKEN` stays `contents: read`.
- The workflow fails unless the actor and the triggering actor are the repository owner. This is a guard, not the security boundary: the boundary is the `main`-only environment plus code owner review of `.github/`.
- A tag ruleset limits creating, updating and deleting `v*` tags to the release app and repository admins.

## Alternatives considered

- **`GITHUB_TOKEN` with a bypass for the GitHub Actions app:** GitHub's documentation lists GitHub Apps as eligible bypass actors but does not say whether the Actions app can be selected. As far as known it cannot in user-owned repos; this is not confirmed.
- **Deploy key:** the bypass entry covers all deploy keys, and the key is a long-lived write credential.
- **Release pull request:** releasing takes two steps.

## Consequences

- Environment, app and rulesets live outside the repo; the setup is described in the [README](../../README.md#releases).
- The app's private key must be rotated manually.
- Release commits skip the pre-merge checks; CI runs on the push to `main`.
- Admins can still push tags by hand as a fallback.
