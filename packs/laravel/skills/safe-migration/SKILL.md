---
name: safe-migration
description: Plan, write or review Laravel schema and data migrations. Use for backfills and constraint changes too.
---

# Safe migration

1. Inspect migration history, model casts, every reader and writer, constraints and
   representative existing rows.
2. Present the data effects, deployment order and rollback, and get approval. Approval to
   write a migration does not authorize running it on live data.
3. Add a new migration and never rewrite a deployed one. On populated tables, prefer a
   nullable column, then a batched backfill, then the constraint. Old code may still be
   writing between those steps.
4. Check indexes, locks, implicit commits and engine-specific SQL on every engine the
   project uses, in tests and live.
5. Make `down()` reverse the schema. If values cannot be recovered, say so in the plan
   and explain restoring from backup.
6. Confirm that the effective connection is disposable before any reset, upgrade or rollback.
7. Test upgrade, kept values and rollback with rows shaped like the old data. Report results
   per engine. An engine you did not test is a gap.
