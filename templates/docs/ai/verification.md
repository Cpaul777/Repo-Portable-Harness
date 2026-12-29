# Verification by change

Combine the rows that apply. Run only relevant tests.

| Change | Evidence to collect |
| --- | --- |
| Text only | Look at the affected output. |
| <<fill: UI, API, data, permissions, jobs, build>> | <<fill: a command or journey that was run once here>> |
| Documentation, skills or agent files | `python scripts/harness/check_harness.py` |

Report each check as passed, failed or skipped, with the reason. Say whether you read
the source or ran it.

## Shared resources

Only one agent at a time may use these:

- <<fill: test database, port, build output, cache, storage folder>>
