---
name: orchestrate
description: Coordinate explicitly requested multi-agent work with bounded roles, one writer per file and independent verification. Only when the user asks for it by name.
disable-model-invocation: true
---

# Orchestrate

You are the parent. You keep scope, approvals, integration and the final result.
In Claude Code, also read [Claude Code](references/claude-code.md). In Antigravity, start
the role agents in `.agents/agents/` with `invoke_subagent` (`harness-mapper` and so on).

## Decide whether to split

Splitting costs tokens, because every child starts cold. Work alone when the task
is one slice or fewer than about four files, when the slices touch the same files
or must land together, or when it is mostly an approval or schema decision.

## Roles

| Role | Does | May write |
| --- | --- | --- |
| `harness_mapper` | Traces source, callers, access and tests | Nothing |
| `harness_worker` | Implements one approved slice | The files the brief assigns |
| `harness_reviewer` | Reviews a stable change independently | Nothing |
| `harness_verifier` | Collects test and running-app evidence, then cleans up | Assigned evidence files |

The definitions are in `.codex/agents/`. If the host cannot select them, paste the
role's `developer_instructions` into a generic child's brief and report that fallback.
"May write nothing" is an instruction, not a sandbox.

## Steps

1. Settle acceptance criteria and approvals. Record the starting state: the commit,
   plus content hashes of any uncommitted files you hand out.
2. Do shared and approval-gated work yourself first, so workers build on something stable.
3. Brief each child: goal, acceptance criteria, snapshot, what you already found,
   exact writable files (or none), resources it owns, checks to run, report format.
   At most three children at once. Children do not start children.
4. One writer per file, tests included. A worker that needs another file stops and asks.
   Nobody stages, reverts or commits another's changes.
5. Run these one at a time: overlapping writes, installs, Git changes, cache clears,
   builds that share output, and anything under "Shared resources" in the project's
   `docs/ai/verification.md`.
6. Review and verify only when the code is stable. A later change to that code
   invalidates the affected findings and checks, so rerun them.
7. Read every result and resolve contradictions. A missing or blocked result is a
   gap, never a pass.
8. Report behavior, files, evidence, each check as passed, failed or skipped, and
   open risks. Orchestration does not authorize a commit, release or message.
