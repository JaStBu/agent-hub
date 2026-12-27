# Task: review pull request #$number

Use the `review-changes` skill (@review-changes). This is a headless run: review directly in this session, never ask.

- Plan: `$plan_path`; it is still present on purpose and is removed by the pipeline after your review. If it is missing, read it from the git history.
- Branch: `$branch` (checked out)
- Changeset: from the merge base of `origin/$base_ref` and `HEAD` to `HEAD`
- Change no files

## Required ending

- The last line of your final message is `Verdict: pass` (no blocker) or `Verdict: blockers`.
- Do not push, do not call GitHub APIs, do not edit protected paths: $protected.
