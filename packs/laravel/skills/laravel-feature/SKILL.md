---
name: laravel-feature
description: Implement a Laravel feature across routes, validation, authorization, persistence and views. Use for new actions or persisted fields. Skip styling-only edits.
---

# Laravel feature

1. Read the project's golden path (`docs/ai/golden-path.md`). Its choices beat Laravel
   defaults and these steps.
2. Trace a comparable feature from its route through middleware, validation, domain
   code, view and tests. Copy its conventions.
3. Reuse the project's permission helpers and record checks. Authorize on the server,
   even when the view hides the control.
4. Reuse existing domain methods for state changes. Check who else calls them and
   what they trigger.
5. Use `safe-migration` for schema changes. Follow a new field everywhere the record is
   created, edited, shown, copied, exported or printed.
6. Add feature tests for the result, the validation errors and a denied user.
