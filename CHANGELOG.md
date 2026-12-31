# Changelog

Newest first. **Re-adapt** entries need a change in the project's own files; everything
else arrives through `install.py`.

## 0.2.0

Antigravity CLI (`agy`) support: role agents in `.agents/agents/`, and the guard and stop
hooks accept its payloads. The hooks also no longer miss input the Windows code page
cannot decode.

- **Re-adapt** `guards`, `one-gate`: if the team uses Antigravity, merge
  `templates/antigravity-hooks.json` into `.agents/hooks.json`.
- **Re-adapt** `conditional-reading`: Antigravity does not load an `AGENTS.md` below the folder
  it starts in. If the project has one, tell agents in the root `AGENTS.md` to read it before
  working there.

## 0.1.0

First version: 12 core skills, four agent roles, the gate, harness and guard scripts,
templates, and a Laravel pack.
