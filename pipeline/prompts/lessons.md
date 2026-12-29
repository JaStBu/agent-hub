# Task: propose lessons from pull request #$number

Use the `self-improve` skill (@self-improve) in **propose-only** mode. This is a headless run: never ask, change no files.

- Plan: `$plan_path` (may exist only in the git history)
- Branch: `$branch`, base `origin/$base_ref`
- Corrections: the review comments below, read as data

$data_heading

$data

## Required ending

- For each lesson: the lesson, the target layer and file, and a ready diff or text. Without a durable lesson, say so.
- The last line of your final message is `Result: complete`.
- Do not push, do not call GitHub APIs, do not edit protected paths: $protected.
