"""The ruminate skill reads only what people and the agent wrote, and only from this repository."""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "core/skills/ruminate/scripts"))

import extract_conversations as ec  # noqa: E402


def entry(who, content, **extra):
    return json.dumps({"type": who, "message": {"content": content}, **extra}, ensure_ascii=False)


class ExtractTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def conversation(self, name, day, *lines):
        path = self.folder / f"{name}.jsonl"
        path.write_text("\n".join(lines), encoding="utf-8")
        stamp = datetime.fromisoformat(f"{day}T12:00").timestamp()
        os.utime(path, (stamp, stamp))
        return path

    def test_only_what_the_two_sides_wrote_is_kept(self):
        path = self.conversation(
            "a", "2026-12-01",
            entry("user", "No"),
            entry("assistant", [{"type": "thinking", "thinking": "hm"}, {"type": "text", "text": "Fixed – €5"}]),
            entry("user", [{"type": "tool_result", "content": "SECRET"}]),
            entry("user", "<system-reminder>rules</system-reminder>Use the glossary"),
            entry("user", "<system-reminder>only rules</system-reminder>"),
            entry("user", "meta", isMeta=True),
            entry("user", "brief for a sub-agent", isSidechain=True),
            entry("user", "summary", isCompactSummary=True),
            entry("user", "from a hook", origin={"kind": "task-notification"}),
            entry("user", "typed", origin={"kind": "human"}),
            '{"type": "user", "message": null}', "[1]", "not json",
        )
        self.assertEqual(ec.messages(path), [
            ("user", "No"), ("assistant", "Fixed – €5"), ("user", "Use the glossary"), ("user", "typed"),
        ])

    def test_long_text_is_cut_and_says_so(self):
        path = self.conversation("a", "2026-12-01", entry("assistant", "x" * 801))
        self.assertEqual(ec.messages(path), [("assistant", "x" * 800 + " [cut]")])

    def test_newest_first_from_the_given_day_without_empty_conversations(self):
        self.conversation("too-old", "2026-11-30", entry("user", "old"))
        self.conversation("first-day", "2026-12-01", entry("user", "first"))
        self.conversation("newest", "2026-12-05", entry("user", "new"), entry("assistant", "done"))
        self.conversation("no-user", "2026-12-04", entry("assistant", "alone"))
        out = self.folder / "out"
        out.mkdir()
        written = ec.extract(self.folder, date(2026, 12, 1), out)
        self.assertEqual([path.name for path in written], ["001_2026-12-05_newest.txt", "002_2026-12-01_first-da.txt"])
        self.assertEqual(written[0].read_text(encoding="utf-8"), "[USER] new\n\n[ASSISTANT] done")

    def test_the_history_folder_follows_claude_codes_naming(self):
        with mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": str(self.folder)}):
            self.assertEqual(ec.history_folder("C:\\Dev\\My_App.v2"), self.folder / "projects/C--Dev-My-App-v2")

    def test_the_root_is_the_repository_the_skill_is_installed_in(self):
        self.assertTrue((ec.ROOT / "core/skills/ruminate/SKILL.md").is_file())

    def test_no_history_is_reported_and_leaves_no_folder(self):
        self.conversation("old", "2026-11-01", entry("user", "old"))
        with mock.patch.object(ec.tempfile, "mkdtemp", side_effect=lambda prefix: str(self.make("out"))):
            for args, message in (
                (["--history", str(self.folder / "missing")], "does not exist"),
                (["--history", str(self.folder), "--since", "2026-12-01"], "No conversations since"),
            ):
                with contextlib.redirect_stdout(io.StringIO()) as printed:
                    self.assertEqual(ec.main(args), 1)
                self.assertIn(message, printed.getvalue())
        self.assertFalse((self.folder / "out").exists())

    def make(self, name):
        (self.folder / name).mkdir()
        return self.folder / name


if __name__ == "__main__":
    unittest.main()
