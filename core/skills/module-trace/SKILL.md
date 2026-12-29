---
name: module-trace
description: Explain one unfamiliar module or user action through a read-only source trace. Use for handover and impact analysis. Skip whole-repository audits.
---

# Module trace

Read only. Do not run commands that change state.

1. Look up the business terms involved in the project's glossary, if it has one.
2. Start where the user or caller starts: a screen, URL, command, event or public
   function. Follow it through access checks, handler, domain logic, storage and
   output, then to its tests. Use real paths and names.
3. Follow validation, permissions, relationships, state changes, background work
   and outgoing messages.
4. Explain the business rules, the edge cases and who else calls this code. Cite
   `file:line`.
5. Report what you read separately from what you ran. Name what stays uncertain
   instead of filling the gap.
