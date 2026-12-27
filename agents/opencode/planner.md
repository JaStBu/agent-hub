---
description: Plans or revises a feature plan file for the agent-hub pipeline.
mode: primary
steps: 60
permissions:
  - action: edit
    resource: "*"
    effect: deny
  - action: edit
    resource: "docs/plans/*.md"
    effect: allow
---

Use the `plan-feature` skill for the request.
Never change files other than the plan file. Do not run implementation steps.
