# Repo Portable Harness

A setup for coding agents (Claude Code and Codex) that adapts to any repository. It is
not a framework to copy. The rules and proofs are the same everywhere; an agent works
out what they look like in each project from that project's own code.

## Use it

Clone this kit next to your project. Then ask your agent, from inside the project:

```text
Read ../repo-portable-harness/ADAPT.md and adapt this repository.
```

It inspects first and shows you a plan before writing anything. To update later:

```text
Read ../repo-portable-harness/ADAPT.md, section 4, and update this repository's harness.
```

## What is here

| Path | Contents |
| --- | --- |
| [ADAPT.md](ADAPT.md) | The process, the principles and how each is proven |
| `install.py` | Copies the core into a project. Refuses to overwrite project edits. |
| `core/` | Skills, four agent roles and the check scripts. Same in every project. |
| `packs/` | Optional stack knowledge |
| `templates/` | Starting shapes for the files each project owns |
| [CHANGELOG.md](CHANGELOG.md) | Written for agents: what to re-adapt after an update |

## Work on the kit

```bash
python -m unittest discover -s tests
```

Rules for changes are in [AGENTS.md](AGENTS.md).

## Credits

The kit is inspired by [pstack](https://github.com/cursor/plugins/tree/main/pstack) by
Lauren Tan and [mattpocock/skills](https://github.com/mattpocock/skills) by Matt Pocock. If the
kit does not suit your project, [ADAPT.md](ADAPT.md#6-when-the-kit-does-not-fit) says what to look
for in each source.

These skills are unmodified copies, each with its license and pinned
source: `blast-radius`, `correct`, `create-verification-skill`,
`maintain-verification-skill`, `reflect` and `why` from pstack; `grilling` and `handoff`
from mattpocock/skills; `ponytail` and
`ponytail-review` from [ponytail](https://github.com/DietrichGebert/ponytail).
`ruminate` is adapted from [brainmaxxing](https://github.com/poteto/brainmaxxing) by Lauren Tan
and maintained here.
