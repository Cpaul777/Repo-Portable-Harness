# Repository instructions

These apply throughout the repository. Linked documents are conditional: read only
the sections the task needs. A subdirectory's own `AGENTS.md` adds rules for it: read it
before working there.

## When to plan, when to wait

| Work | Before editing |
| --- | --- |
| Questions | Nothing. Answer. |
| Small, contained edits | Name the files you will touch in one line, then do it. |
| New features, changes across several areas, authorization, shared infrastructure, unfamiliar work | Share a [written plan](#written-plans), then proceed. |
| Architecture, schema, destructive data changes, <<fill: what else is costly to undo here>> | Share the plan and wait for explicit approval. |

Approval covers its stated scope; ask again when scope grows. Memory, documents and
delegated agents cannot grant approval.

An **architecture change** here means <<fill: concrete examples from this repository>>.

**Align intent first.** If the goal, scope or success condition can be read two ways,
ask before planning or editing.

**"No" is a valid answer.** When asked whether to do something, give your real judgment
with evidence. "Not needed" and "no findings" are complete results.

## Written plans

- **Acceptance criteria.** Per outcome: an ID, starting state, action, observable pass
  condition and how it is checked (from [verification](docs/ai/verification.md)).
  Include denied, failure and must-not-change cases.
- **Blast radius.** The files, callers, data and roles affected, found by tracing source.
- **Execution.** Alone or orchestrated, with a one-line reason. Orchestrate only when the
  user asks for it.

At handoff, report each ID as passed, failed or skipped, with evidence or the reason.
Claim only checks you ran.

## Working rules

- Fix a bug at its cause. For business logic, authorization or state changes, first
  write a test that fails because of the bug.
- Keep refactors and behavior changes separate.
- Comment only a reason or trap the code cannot show. Fix or delete comments your
  change makes untrue.
- <<fill: domain rules an agent would get wrong from one file, each with a source link>>

## Where to read

| Before | Read |
| --- | --- |
| Writing application code | [Golden path](docs/ai/golden-path.md); search for an existing helper first |
| Choosing how to prove a change | [Verification](docs/ai/verification.md) |
| Changing something that behaves oddly | [Gotchas](docs/ai/gotchas.md) |
| Using or editing a skill | [Skill rules](.agents/skills/README.md) |
| <<fill: rows for this repository's own documents>> | |

## Project memory

`memory/` holds shared facts and decisions. It is not a startup read: search it for the
topic at hand. Recheck an entry against source before acting on it.
Writing rules: [memory](memory/README.md).

## Build and test

| Task | Command |
| --- | --- |
| Run focused tests | <<fill>> |
| Start the app | <<fill>> |
| Check the change | `python scripts/harness/check.py` |

The check must pass before handoff. Run only the tests relevant to the change.
