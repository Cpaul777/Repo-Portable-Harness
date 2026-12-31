# Skill rules

Kit file: do not edit it in a project. Project rules go in `docs/ai/skills.md`.

Order of authority: the user, then `AGENTS.md`, then `docs/ai/skills.md` if it
exists, then this file, then the skill. A skill never widens the task's scope or
replaces an approval.

| Request | Skill |
| --- | --- |
| Write, fix or refactor code | `ponytail` |
| Review a change | `ponytail-review` |
| Explain one action or module without editing | `module-trace` |
| Prove behavior in the running app | the project's `verify-<app>` |
| Stress-test a plan by interview | `grilling` |
| Multi-agent work (by name) | `orchestrate` |
| Create or audit the verification skill (by name) | `create-verification-skill`, `maintain-verification-skill` |
| Check what a change could break elsewhere (by name) | `blast-radius` |
| Explain why something is built this way (by name) | `why` |
| Learn from a session, or stop a repeated mistake (by name) | `reflect`, `correct` |
| Pass the work to a new session (by name) | `handoff` |

"By name" means only when the user asks for that skill.

## Overrides for copied skills

A skill with a `SOURCE.md` is an unmodified upstream copy. These rules win over it:

- **All:** where a skill says `.cursor/skills/`, use `.agents/skills/`. Skip steps that
  name a skill that is not installed, such as `arena`, `how` or `unslop`. Use
  subagents only when the user asks for multi-agent work. Do not open a pull
  request or schedule work unless the user asks.
- **`create-verification-skill`:** after writing the skill, run
  `scripts/harness/check_harness.py --sync` to create its Claude Code pointer.
- **`maintain-verification-skill`:** read the sources directly instead of starting
  one subagent per feature.
- **`correct`:** report the mistake classes and proposed fixes first. Edit after approval.
- **`reflect`:** after approval, edit the project's own skills. For a kit or copied
  skill, write the lesson in `docs/ai/skills.md`.
- **`why`:** if pull request discussions are unavailable, use Git history and
  `memory/decisions.md`, and say what was not checked.
- **`grilling`:** look up facts directly.
- **`handoff`:** put what the next session needs in the prompt itself, because
  another machine cannot read this one's temporary folder.

## Adding a project skill

Write it in `.agents/skills/<name>/SKILL.md` with `name` and `description`
frontmatter, then run `scripts/harness/check_harness.py --sync`. Codex and
Antigravity read the original. Claude Code finds it through the generated pointer.
