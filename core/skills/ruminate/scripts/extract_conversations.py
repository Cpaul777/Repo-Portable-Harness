"""Write past Claude Code conversations about this repository as text, for the ruminate skill.

    python .agents/skills/ruminate/scripts/extract_conversations.py                      the last 30 days
    python .agents/skills/ruminate/scripts/extract_conversations.py --since 2026-11-01   from that day on
    python .agents/skills/ruminate/scripts/extract_conversations.py --history FOLDER     another history folder

Prints the folder it wrote to. That folder holds private conversations: delete it after use.
Adapted from https://github.com/poteto/brainmaxxing (MIT, see ../LICENSE).
"""
import argparse
import json
import os
import re
import sys
import tempfile
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]  # the repository that holds .agents/
LIMITS = {"user": 3000, "assistant": 800}  # the user's words carry the lessons
INJECTED = re.compile(r"<(system-reminder|task-notification|local-command-\w+)\b.*?</\1>", re.S)


def history_folder(root=ROOT):
    """Claude Code names a project's folder after its path, with - for every other character."""
    config = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
    return config / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(root))


def messages(path):
    """What the user and the assistant wrote, without tool output, sub-agents or injected text."""
    found = []
    with open(path, encoding="utf-8", errors="replace") as lines:
        for line in lines:
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            if not isinstance(entry, dict) or entry.get("type") not in LIMITS:
                continue
            if entry.get("isMeta") or entry.get("isSidechain") or entry.get("isCompactSummary"):
                continue
            origin = entry.get("origin")
            if entry["type"] == "user" and isinstance(origin, dict) and origin.get("kind", "human") != "human":
                continue
            message = entry.get("message")
            content = message.get("content") if isinstance(message, dict) else None
            if isinstance(content, str):
                content = [{"type": "text", "text": content}]
            for block in content if isinstance(content, list) else []:
                if not isinstance(block, dict) or block.get("type") != "text":
                    continue
                text = INJECTED.sub("", str(block.get("text", ""))).strip()
                limit = LIMITS[entry["type"]]
                if len(text) > limit:
                    text = text[:limit] + " [cut]"
                if text:
                    found.append((entry["type"], text))
    return found


def extract(history, since, out):
    """Write one file per conversation the user took part in, newest first. Returns the files."""
    changed = {path: datetime.fromtimestamp(path.stat().st_mtime) for path in history.glob("*.jsonl")}
    written = []
    for path in sorted(changed, key=changed.get, reverse=True):
        if changed[path].date() < since:
            break
        found = messages(path)
        if not any(who == "user" for who, _ in found):
            continue
        target = out / f"{len(written) + 1:03d}_{changed[path]:%Y-%m-%d}_{path.stem[:8]}.txt"
        target.write_text("\n\n".join(f"[{who.upper()}] {text}" for who, text in found), encoding="utf-8")
        written.append(target)
    return written


def main(argv):
    parser = argparse.ArgumentParser(description="Write past Claude Code conversations as text.")
    parser.add_argument("--since", type=date.fromisoformat, default=date.today() - timedelta(days=30))
    parser.add_argument("--history", type=Path, default=history_folder())
    args = parser.parse_args(argv)
    if not args.history.is_dir():
        print(f"No conversations for this repository on this computer: {args.history} does not exist.\n"
              f"If Claude Code was started in another folder, pick it under {args.history.parent} and pass --history.")
        return 1
    out = Path(tempfile.mkdtemp(prefix="conversations-"))
    written = extract(args.history, args.since, out)
    if not written:
        out.rmdir()
        print(f"No conversations since {args.since} in {args.history}")
        return 1
    size = sum(path.stat().st_size for path in written)
    print(f"{len(written)} conversation(s) since {args.since}, {size // 1024} KB. Delete this folder after use:\n{out}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
