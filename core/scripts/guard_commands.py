"""PreToolUse hook for Claude Code and Antigravity: block the commands listed as [[guard]] in harness.toml.

Reads the hook JSON on stdin. Blocks with the guard's message when a shell command
matches `block` and no later argument matches `unless`. Claude Code expects exit 2 and
the message on stderr; Antigravity expects exit 0 and a JSON decision on stdout.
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
        payload = json.load(sys.stdin.buffer)  # bytes: the Windows code page may not decode UTF-8
        antigravity = "toolCall" in payload
        command = (payload["toolCall"].get("args", {}).get("CommandLine", "") if antigravity
                   else payload.get("tool_input", {}).get("command", ""))
        guards = load_config(ROOT).get("guard", [])
    except (ValueError, AttributeError, TypeError, HarnessError):
        return 0
    if isinstance(command, str) and (guard := blocked_by(command, guards)):
        message = f"Blocked: {guard.get('message', 'this command is guarded in harness.toml.')}"
        if antigravity:
            print(json.dumps({"decision": "deny", "reason": message}))
            return 0
        print(message, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
