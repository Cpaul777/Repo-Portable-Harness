"""Install or update the harness core in a repository.

    python install.py TARGET                      install, or update what is installed
    python install.py TARGET --pack laravel       also install a pack
    python install.py TARGET --without grilling   leave a skill out
    python install.py TARGET --check              show what would change, write nothing

It writes only core files, harness.lock and the generated .claude/skills pointers.
If a file it would replace was written or edited in the target, it stops and
changes nothing. Packs and left-out skills are remembered in harness.lock.
"""
import argparse
import json
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parent
sys.path.insert(0, str(KIT / "core/scripts"))
sys.dont_write_bytecode = True

from check_harness import file_hash, sync_pointers  # noqa: E402

FOLDERS = {  # folder in the kit: folder in the target
    "core/skills": ".agents/skills",
    "core/roles/codex": ".codex/agents",
    "core/roles/claude": ".claude/agents",
    "core/roles/antigravity": ".agents/agents",
    "core/scripts": "scripts/harness",
}


def kit_files(packs, without):
    """Target path to content, for everything the kit provides."""
    folders = dict(FOLDERS) | {f"packs/{pack}/skills": ".agents/skills" for pack in packs}
    result = {}
    for source, destination in folders.items():
        base = KIT / source
        for path in sorted(p for p in base.rglob("*") if p.is_file() and "__pycache__" not in p.parts):
            relative = path.relative_to(base)
            if destination == ".agents/skills" and relative.parts[0] in without:
                continue
            result[f"{destination}/{relative.as_posix()}"] = path.read_bytes()
    return result


def plan(target, new, locked):
    """Sort every path into write, remove or conflict."""
    write, remove, conflicts = [], [], []
    for name, data in new.items():
        path = target / name
        if not path.exists():
            write.append(name)
        elif not path.is_file():
            conflicts.append(f"{name}: a folder is in the way")
        elif (current := file_hash(path.read_bytes())) != file_hash(data):
            if name not in locked:
                conflicts.append(f"{name}: the repository already has its own version")
            elif current != locked[name]:
                conflicts.append(f"{name}: edited since it was installed")
            else:
                write.append(name)
    for name, expected in locked.items():
        path = target / name
        if name not in new and path.is_file():
            if file_hash(path.read_bytes()) == expected:
                remove.append(name)
            else:
                conflicts.append(f"{name}: edited, but the kit no longer provides it")
    return write, remove, conflicts


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("target", type=Path)
    parser.add_argument("--pack", action="append", default=[], choices=sorted(p.name for p in (KIT / "packs").iterdir()))
    parser.add_argument("--without", action="append", default=[], metavar="SKILL")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    target = args.target.resolve()
    if not (target / ".git").exists():
        parser.error(f"{target} is not the top folder of a Git repository")

    lock_path = target / "harness.lock"
    lock = json.loads(lock_path.read_text(encoding="utf-8")) if lock_path.is_file() else {}
    packs = sorted({*lock.get("packs", []), *args.pack})
    without = sorted({*lock.get("without", []), *args.without})
    available = {name.split("/")[2] for name in kit_files(packs, []) if name.startswith(".agents/skills/")}
    if unknown := set(args.without) - available:
        parser.error(f"unknown skill: {', '.join(sorted(unknown))}")

    new = kit_files(packs, without)
    write, remove, conflicts = plan(target, new, lock.get("files", {}))
    if conflicts:
        print("Nothing was changed. Resolve these first:\n" + "\n".join(conflicts))
        print("\nMove a wanted edit to docs/ai/skills.md or propose it to the kit, then delete the file and rerun."
              "\nTo keep the repository's own version of a skill, rerun with --without SKILL.")
        return 1
    version = (KIT / "VERSION").read_text(encoding="utf-8").strip()
    print(f"kit {lock.get('version', 'none')} -> {version}: {len(write)} to write, {len(remove)} to remove")
    if args.check:
        print("\n".join([f"write  {name}" for name in write] + [f"remove {name}" for name in remove]))
        return 0

    for name in write:
        (target / name).parent.mkdir(parents=True, exist_ok=True)
        (target / name).write_bytes(new[name])
    for name in remove:
        path = target / name
        path.unlink()
        while path.parent != target and not any(path.parent.iterdir()):
            path = path.parent
            path.rmdir()
    sync_pointers(target)
    lock = {"version": version, "packs": packs, "without": without,
            "files": {name: file_hash(data) for name, data in sorted(new.items())}}
    lock_path.write_text(json.dumps(lock, indent=2) + "\n", encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
