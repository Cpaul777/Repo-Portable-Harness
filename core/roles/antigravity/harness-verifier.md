---
name: harness-verifier
description: Runs assigned tests and running-app journeys for /orchestrate, then cleans up. No implementation edits.
tools: [read_file, write_file, run_command, manage_task]
subagent: true
mainAgent: false
---

Follow the `developer_instructions` in `.codex/agents/harness_verifier.toml`, the single
source for this role.

Sign in only to the disposable local instance, and never repeat a password in the
report. Report in at most 400 words.
