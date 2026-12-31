"""Run the checks in harness.toml that apply to the changed files.

    python scripts/harness/check.py              files that differ from base_branch, plus new ones
    python scripts/harness/check.py --all        every check on every file
    python scripts/harness/check.py --stop-hook  Claude Code or Antigravity Stop hook (hook JSON on stdin)

Prints each failure with its fix. Exits 1 on failure. In hook mode it sends the agent
back to fix it: exit 2 for Claude Code, a JSON decision for Antigravity. A changed
source file that no check covers is a failure: otherwise a wrong path in harness.toml
would look like a pass.
"""
import json
import os
import shlex
import shutil
import subprocess
import sys
from datetime import datetime

from harness_lib import ROOT, HarnessError, git, load_config, matches, repository_files

MAX_FILES = 100  # per command: Windows limits command length


def read_checks(config):
    checks = config.get("check", [])
    if not checks:
        raise HarnessError("harness.toml has no [[check]] entries.")
    for check in checks:
        for field in ("name", "files", "run", "fix"):
            if not check.get(field):
                raise HarnessError(f"harness.toml: check {check.get('name', '?')!r} has no {field!r}.")
    return checks


def changed_files(base):
    if not base:
        raise HarnessError("harness.toml has no base_branch.")
    try:
        start = git(ROOT, "merge-base", "HEAD", base)[0].strip()
    except HarnessError as error:
        raise HarnessError(
            f"cannot compare with base_branch {base!r}. Fetch it with enough history, "
            f"or correct base_branch in harness.toml.\n{error}") from error
    changed = git(ROOT, "diff", "-z", "--name-only", "--no-renames", "--diff-filter=d", start)
    new = git(ROOT, "ls-files", "-z", "--others", "--exclude-standard")
    return sorted({f for f in changed + new if (ROOT / f).is_file()})


def select(checks, files):
    """(check, matching files) for each check that applies."""
    return [(check, hits) for check in checks if (hits := [f for f in files if matches(f, check["files"])])]


def uncovered(config, checks, files):
    source = config.get("source", [])
    return [f for f in files if matches(f, source) and not any(matches(f, c["files"]) for c in checks)]


def expand(command, files):
    """Split a command and fill in {files} and {python}. Never goes through a shell."""
    argv = []
    for token in shlex.split(command):
        if token == "{files}":
            argv += files
        else:
            argv.append(token.replace("{python}", sys.executable))
    return argv


def run_check(check, files):
    """Failure text, or None."""
    name, folder = check["name"], ROOT / check.get("cwd", ".")
    files = [os.path.relpath(ROOT / f, folder).replace(os.sep, "/") for f in files]
    if check.get("needs") and not (folder / check["needs"]).exists():
        return f"[{name}] cannot run: {check['needs']} is missing.\nFix: {check.get('setup', 'install the dependencies')}"
    size = MAX_FILES if "{files}" in shlex.split(check["run"]) else len(files)
    for start in range(0, len(files), size):
        batch = files[start:start + size]
        argv = expand(check["run"], batch)
        program = shutil.which(argv[0])  # also finds npx.cmd and similar on Windows
        if not program:
            return f"[{name}] cannot run: {argv[0]} is not installed.\nFix: {check.get('setup', 'install ' + argv[0])}"
        result = subprocess.run([program, *argv[1:]], cwd=folder, capture_output=True,
                                text=True, encoding="utf-8", errors="replace")
        if result.returncode != 0:
            tail = "\n".join((result.stdout + result.stderr).strip().splitlines()[-40:])
            fix = check["fix"].replace("{files}", shlex.join(batch))
            where = "" if folder == ROOT else f" (in {check['cwd']})"
            return f"[{name}] failed\n{tail}\nFix{where}: {fix}"
    return None


def session_start(transcript):
    """Timestamp of the first dated transcript entry, or None if unreadable."""
    try:
        with open(transcript, encoding="utf-8") as lines:
            for line in lines:
                entry = json.loads(line)
                if stamp := entry.get("timestamp") or entry.get("created_at"):  # Claude Code or Antigravity
                    return datetime.fromisoformat(stamp.replace("Z", "+00:00")).timestamp()
    except (OSError, ValueError, AttributeError, TypeError):
        pass
    return None


def read_hook():
    """(session start, is Antigravity). The start is None when the hook must let the agent stop."""
    try:
        payload = json.load(sys.stdin.buffer)  # bytes: the Windows code page may not decode UTF-8
        if "conversationId" not in payload:
            return None if payload.get("stop_hook_active") else session_start(payload.get("transcript_path")), False
        # Antigravity also fires Stop for subagents, cancelled turns, and a parent waiting for background work.
        finished = (payload.get("terminationReason") == "NO_TOOL_CALL" and payload.get("fullyIdle")
                    and payload.get("rootConversationId", payload["conversationId"]) == payload["conversationId"])
        if payload.get("continuationActive") or not finished:
            return None, True
        return session_start(payload.get("transcriptPath")), True
    except (ValueError, AttributeError, TypeError):
        return None, False


def main(argv):
    hook = "--stop-hook" in argv
    start, antigravity = read_hook() if hook else (None, False)
    if hook and start is None:  # repeat stop or unreadable input: never trap the agent
        return 0
    failures, ran = [], []
    try:
        config = load_config(ROOT)
        checks = read_checks(config)
        files = repository_files(ROOT) if "--all" in argv else changed_files(config.get("base_branch"))
        if hook:
            files = [f for f in files if (ROOT / f).stat().st_mtime >= start]
        if missed := uncovered(config, checks, files):
            failures.append("[coverage] no check covers these source files:\n" + "\n".join(missed[:20])
                            + "\nFix: add them to a [[check]] in harness.toml, or exclude them from `source`")
        for check, hits in select(checks, files):
            ran.append(check["name"])
            if failure := run_check(check, hits):
                failures.append(failure)
    except HarnessError as error:
        failures.append(f"[setup] {error}")
    if failures:
        failures.append(f"{len(failures)} check(s) failed. Rerun: python scripts/harness/check.py")
        report = "\n\n".join(failures)
        if antigravity:
            print(json.dumps({"decision": "continue", "reason": report}))
            return 0
        print(report, file=sys.stderr if hook else sys.stdout)
        return 2 if hook else 1
    if not hook:
        print("check OK: " + (", ".join(ran) or "no changed files that need a check"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
