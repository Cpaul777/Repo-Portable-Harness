# Claude Code

Start the role agents in `.claude/agents/` by `subagent_type`. Each sets its own model:

| Work | Who | Model |
| --- | --- | --- |
| Approvals, schema, integration, shared files, final report | you | session model |
| Read-only search and inventories | `harness-mapper` | haiku |
| One approved slice | `harness-worker` | sonnet |
| Independent review | `harness-reviewer` | sonnet |
| Tests and running-app journeys | `harness-verifier` | sonnet |

- Use a stronger model for the reviewer only when the change touches authorization,
  money, or schema and data deletion.
- Do not use `subagent_type: "fork"`: it copies your whole context on your model.
- If a role is not found, use `general-purpose` with the same model and paste the role's
  `developer_instructions` from `.codex/agents/`.
- Keep a brief under about 60 lines. Give paths, line numbers and decisions, so the child
  does not search again.
- Run children in the background and do your own slice meanwhile. Do not poll.
- For a follow-up, use `SendMessage` to the same child instead of starting a new one.
- Do small fixes yourself, and review changes under about 50 lines yourself.
