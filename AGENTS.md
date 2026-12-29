# Working on the kit

This repository is public and is copied into other projects.

- Never name a project that uses the kit, or include its paths, terms, data or problems.
- `core/` must work for any stack. Stack knowledge goes in `packs/`. A value that differs
  between projects goes in `harness.toml`.
- Add a rule only after it helped in two repositories ([ADAPT.md](ADAPT.md), section 5).
- Do not edit a skill that has a `SOURCE.md`. Put the override in `core/skills/README.md`.
- A wrong assumption must fail loudly. A check that matched nothing must not look like a pass.
- For every change that reaches projects, raise `VERSION` and add a `CHANGELOG.md` entry.
  Mark it **Re-adapt** if projects must change their own files.
- Run `python -m unittest discover -s tests` before handing off.
