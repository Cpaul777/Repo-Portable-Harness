"""Shared by the harness scripts: configuration, path patterns and Git."""
import functools
import re
import subprocess
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class HarnessError(Exception):
    """A setup problem the reader can fix. The message says how."""


def load_config(root):
    path = root / "harness.toml"
    if not path.is_file():
        raise HarnessError("harness.toml is missing. Create it from the kit's templates/harness.toml.")
    try:
        return tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as error:
        raise HarnessError(f"harness.toml is not valid TOML: {error}") from error


@functools.cache
def _regex(pattern):
    """`*` stays inside one folder, `**` crosses folders and may match none."""
    out = ""
    for part in re.split(r"(\*\*/|\*\*|\*|\?)", pattern):
        out += {"**/": "(?:.*/)?", "**": ".*", "*": "[^/]*", "?": "[^/]"}.get(part, re.escape(part))
    return re.compile(out + r"\Z")


def matches(path, patterns):
    """True when a pattern matches and no `!pattern` excludes the path."""
    if any(_regex(p[1:]).match(path) for p in patterns if p.startswith("!")):
        return False
    return any(_regex(p).match(path) for p in patterns if not p.startswith("!"))


def git(root, *args):
    """NUL-separated Git output as a list. Raises instead of returning an empty list on failure."""
    result = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, encoding="utf-8")
    if result.returncode != 0:
        raise HarnessError(f"git {' '.join(args)} failed: {result.stderr.strip()}")
    return [item for item in result.stdout.split("\0") if item]


def repository_files(root):
    """Tracked files plus new files that are not ignored."""
    listed = git(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard")
    return sorted({f for f in listed if (root / f).is_file()})
