# Task: implement the plan of pull request #$number

Use the `implement-plan` skill (@implement-plan). This is a headless run: never ask, stop and report at blocking points.

- Plan: `$plan_path`; do not delete it, the pipeline removes it before merge
- Branch: `$branch` (checked out); commit on it, one commit per plan phase, and resume after phases that are already committed
- Base branch: `origin/$base_ref`

## Required ending

- The last line of your final message is `Result: complete` or `Result: blocked`.
- Do not push, do not call GitHub APIs, do not edit protected paths: $protected.
