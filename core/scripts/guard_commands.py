"""Claude Code PreToolUse hook: block the commands listed as [[guard]] in harness.toml.

Reads the hook JSON on stdin. Exits 2 with the guard's message when a Bash or
PowerShell command matches `block` and no later argument matches `unless`.
Anything it cannot parse is allowed: this stops accidents, it is not a sandbox.
"""
import json
import re
import shlex
import sys

from harness_lib import ROOT, HarnessError, load_config, matches

OPERATORS = ";|&\n()"


def segments(command):
    """Token lists per shell command, split on operators outside quotes."""
    command = command.replace("\\", "/")  # Windows paths; shlex would eat backslashes
    lexer = shlex.shlex(command, posix=True, punctuation_chars=OPERATORS)
    lexer.whitespace, lexer.whitespace_split, lexer.commenters = " \t\r", True, ""
    try:
        found = list(lexer)
    except ValueError:  # unbalanced quote: split blindly rather than allow
        return [part.split() for part in re.split(r"[;|&\n()]+", command)]
    result = [[]]
    for token in found:
        if set(token) <= set(OPERATORS):
            result.append([])
        else:
            result[-1].append(token)
    return result


def program(token):
    """`vendor/bin/pest.bat` and `pest` are the same program."""
    return re.sub(r"\.(bat|cmd|exe|phar|ps1)$", "", token.split("/")[-1].lower())


def allowed_by(arg, unless):
    """A rule starting with `-` is a flag prefix; any other rule is a path pattern."""
    if arg.startswith("-"):
        return any(arg.startswith(rule) for rule in unless if rule.startswith("-"))
    path = arg.removeprefix("./").rstrip("/")
    return matches(path, [rule for rule in unless if not rule.startswith("-")])


def blocked_by(command, guards):
    """The first guard that blocks this command, or None."""
    for tokens in segments(command):
        for guard in guards:
            for rule in guard.get("block", []):
                first, *others = rule.split()
                for i, token in enumerate(tokens):
                    end = i + 1 + len(others)
                    if program(token) == program(first) and tokens[i + 1:end] == others:
                        if not any(allowed_by(arg, guard.get("unless", [])) for arg in tokens[end:]):
                            return guard
    return None


def main():
    try:
        command = json.load(sys.stdin).get("tool_input", {}).get("command", "")
        guards = load_config(ROOT).get("guard", [])
    except (ValueError, AttributeError, HarnessError):
        return 0
    if isinstance(command, str) and (guard := blocked_by(command, guards)):
        print(f"Blocked: {guard.get('message', 'this command is guarded in harness.toml.')}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
