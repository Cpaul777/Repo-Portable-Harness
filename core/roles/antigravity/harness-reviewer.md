---
name: harness-reviewer
description: Independent review of a stable change for /orchestrate - correctness, authorization, data loss, regressions. No edits.
tools: [read_file, run_command, manage_task]
subagent: true
mainAgent: false
---

Follow the `developer_instructions` in `.codex/agents/harness_reviewer.toml`, the single
source for this role.

Report at most 8 findings, most severe first, each with a one-line fix idea.
