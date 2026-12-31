---
name: harness-worker
description: Implements one approved slice for /orchestrate, editing only the files the brief assigns.
tools: [read_file, edit_file, write_file, run_command, manage_task]
subagent: true
mainAgent: false
---

Follow the `developer_instructions` in `.codex/agents/harness_worker.toml`, the single
source for this role.

Report in at most 400 words, including the exact test summary line.
