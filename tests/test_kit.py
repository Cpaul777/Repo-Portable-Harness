"""Install the kit into throwaway repositories and exercise the scripts there."""
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
sys.dont_write_bytecode = True
sys.path[:0] = [str(KIT), str(KIT / "core/scripts")]

import guard_commands  # noqa: E402
import harness_lib  # noqa: E402

CONFIG = """
base_branch = "main"
source = ["src/**"]
[[check]]
name = "no tabs"
files = ["src/**/*.txt"]
run = "{python} tools/no_tabs.py {files}"
fix = "remove tabs from {files}"
[[check]]
name = "harness"
files = ["**/*.md", ".agents/**", "harness.toml"]
run = "{python} scripts/harness/check_harness.py"
fix = "fix it"
[principles]
"""
NO_TABS = "import sys\nsys.exit(any('\\t' in open(f).read() for f in sys.argv[1:]))\n"
PRINCIPLES = ["approval-gates", "written-plans", "safe-tests", "feature-map", "golden-path", "one-gate",
              "guards", "orchestration", "conditional-reading", "memory", "glossary"]


class Repository(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.git("init", "-q", "-b", "main")
        self.write("AGENTS.md", "# Rules\n")
        self.write("tools/no_tabs.py", NO_TABS)
        self.write("harness.toml", CONFIG + "".join(f'{p} = "adapted: AGENTS.md"\n' for p in PRINCIPLES))
        self.assertEqual(self.install().returncode, 0)
        self.commit()
        self.git("switch", "-q", "-c", "work")

    def git(self, *args):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
                       cwd=self.root, check=True, capture_output=True)

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-qm", "x")

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
        return path

    def python(self, *args, **options):
        return subprocess.run([sys.executable, *map(str, args)], cwd=self.root, capture_output=True, text=True, **options)

    def install(self, *args):
        return self.python(KIT / "install.py", self.root, *args)

    def check(self, *args, **options):
        return self.python("scripts/harness/check.py", *args, **options)

    def harness(self, *args):
        return self.python("scripts/harness/check_harness.py", *args)


class Gate(Repository):
    def test_passes_and_names_the_checks_that_ran(self):
        self.write("src/a.txt", "fine")
        result = self.check()
        self.assertEqual((result.returncode, result.stdout.strip()), (0, "check OK: no tabs"))

    def test_fails_with_the_fix_for_committed_and_new_files(self):
        self.write("src/deep/a b.txt", "\t")
        self.assertIn("Fix: remove tabs from 'src/deep/a b.txt'", self.check().stdout)
        self.commit()
        self.assertEqual(self.check().returncode, 1)

    def test_source_file_without_a_check_fails(self):
        self.write("src/a.js", "x")
        result = self.check()
        self.assertEqual(result.returncode, 1)
        self.assertIn("no check covers these source files:\nsrc/a.js", result.stdout)

    def test_unknown_base_branch_fails(self):
        path = self.root / "harness.toml"
        path.write_text(path.read_text().replace('"main"', '"origin/nope"'))
        result = self.check()
        self.assertEqual(result.returncode, 1)
        self.assertIn("cannot compare with base_branch 'origin/nope'", result.stdout)

    def test_missing_program_fails(self):
        path = self.root / "harness.toml"
        path.write_text(path.read_text().replace("{python} tools", "no-such-program tools"))
        self.write("src/a.txt", "fine")
        self.assertIn("no-such-program is not installed", self.check().stdout)

    def test_runs_in_cwd_with_relative_paths_and_splits_long_lists(self):
        path = self.root / "harness.toml"
        path.write_text(path.read_text().replace('name = "no tabs"', 'name = "no tabs"\ncwd = "src"')
                        .replace("tools/no_tabs.py", "../tools/no_tabs.py"))
        for number in range(150):
            self.write(f"src/{number:03}.txt", "fine")
        self.assertEqual(self.check().returncode, 0)
        self.write("src/149.txt", "\t")
        self.assertIn("Fix (in src): remove tabs from 100.txt", self.check().stdout)

    def test_stop_hook_blocks_once_and_only_for_this_session(self):
        self.write("src/a.txt", "\t")
        for started, active, expected in (("2020-01-01T00:00:00Z", False, 2), ("2020-01-01T00:00:00Z", True, 0),
                                          ("2100-01-01T00:00:00Z", False, 0)):
            log = self.write(".git/log.jsonl", json.dumps({"timestamp": started}))
            payload = json.dumps({"transcript_path": str(log), "stop_hook_active": active})
            self.assertEqual(self.check("--stop-hook", input=payload).returncode, expected)
        self.assertEqual(self.check("--stop-hook", input="nonsense").returncode, 0)

    def test_antigravity_stop_hook_continues_once_and_only_when_the_main_agent_is_done(self):
        self.write("src/a.txt", "\t")
        log = self.write(".git/log.jsonl", json.dumps({"created_at": "2020-01-01T00:00:00Z"}))
        done = {"conversationId": "a", "rootConversationId": "a", "transcriptPath": str(log), "fullyIdle": True,
                "terminationReason": "NO_TOOL_CALL", "continuationActive": False, "lastUserInput": "\u201dhi\u201d"}
        for change, blocks in (({}, True), ({"continuationActive": True}, False), ({"rootConversationId": "b"}, False),
                               ({"fullyIdle": False}, False), ({"terminationReason": "USER_CANCELED"}, False)):
            with self.subTest(change):
                payload = json.dumps(done | change, ensure_ascii=False)
                result = self.check("--stop-hook", input=payload, encoding="utf-8")
                self.assertEqual((result.returncode, result.stderr), (0, ""))
                if blocks:
                    answer = json.loads(result.stdout)
                    self.assertEqual(answer["decision"], "continue")
                    self.assertIn("Fix: remove tabs from src/a.txt", answer["reason"])
                else:
                    self.assertEqual(result.stdout, "")

    def test_guard_hook_answers_each_agent_in_its_own_format(self):
        with (self.root / "harness.toml").open("a") as file:
            file.write('[[guard]]\nblock = ["npm test"]\nmessage = "name the files"\n')
        def guard(payload):
            return self.python("scripts/harness/guard_commands.py", encoding="utf-8",
                               input=json.dumps(payload | {"lastUserInput": "\u201dhi\u201d"}, ensure_ascii=False))
        for command, blocked in (("npm test", True), ("npm ci", False)):
            with self.subTest(command):
                claude = guard({"tool_input": {"command": command}})
                self.assertEqual((claude.returncode, "name the files" in claude.stderr), (2 if blocked else 0, blocked))
                agy = guard({"toolCall": {"name": "run_command", "args": {"CommandLine": command}}})
                self.assertEqual((agy.returncode, agy.stderr), (0, ""))
                answer = {"decision": "deny", "reason": "Blocked: name the files"} if blocked else None
                self.assertEqual(json.loads(agy.stdout) if agy.stdout else None, answer)


class Harness(Repository):
    def problem(self, text):
        result = self.harness()
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn(text, result.stdout)

    def test_fresh_install_is_clean(self):
        result = self.harness()
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("adapted: approval-gates", result.stdout)

    def test_a_blocked_principle_is_named(self):
        path = self.root / "harness.toml"
        path.write_text(path.read_text().replace('memory = "adapted: AGENTS.md"', 'memory = "blocked: no owner"'))
        self.assertIn("\nblocked: memory\n", self.harness().stdout)

    def test_windows_line_endings_are_not_an_edit(self):
        path = self.root / ".agents/skills/why/SKILL.md"
        path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
        self.assertEqual(self.harness().returncode, 0, self.harness().stdout)

    def test_reports_an_edited_core_file(self):
        with (self.root / ".agents/skills/README.md").open("a") as file:
            file.write("more\n")
        self.problem(".agents/skills/README.md: core file was edited")

    def test_reports_a_broken_antigravity_agent(self):
        self.write(".agents/agents/own.md", "---\nname: own\n---\nFollow `.codex/agents/gone.toml`.\n")
        self.problem(".agents/agents/own.md: missing description")
        self.problem(".agents/agents/own.md: references missing .codex/agents/gone.toml")

    def test_reports_ignored_core_files(self):
        self.write(".gitignore", ".codex/\n")
        self.git("rm", "-rq", "--cached", ".codex")
        self.problem("ignored by Git")

    def test_reports_links_placeholders_and_principles(self):
        self.write("docs/ai/x.md", "# A `b` c\n[ok](#a-b-c) [bad](gone.md) [worse](#nope)\n<<fill: this>>\n")
        path = self.root / "harness.toml"
        path.write_text(path.read_text().replace('memory = "adapted: AGENTS.md"', 'memory = "adapted: nowhere"')
                        .replace('glossary = "adapted: AGENTS.md"', 'glossary = "skipped"'))
        out = self.harness().stdout
        for text in ("broken link gone.md", "missing heading #nope", "placeholder", "nowhere does not exist",
                     "principle glossary: write"):
            self.assertIn(text, out)
        self.assertNotIn("#a-b-c", out)

    def test_project_skill_gets_a_pointer_and_loses_it(self):
        skill = self.write(".agents/skills/verify-app/SKILL.md", '---\nname: verify-app\ndescription: "Say \\"hi\\": now"\n---\n')
        self.problem("skill verify-app: Claude pointer is missing")
        self.assertEqual(self.harness("--sync").returncode, 0)
        pointer = self.root / ".claude/skills/verify-app/SKILL.md"
        self.assertIn('description: "Say \\"hi\\": now"', pointer.read_text())
        skill.unlink()
        self.harness("--sync")
        self.assertFalse(pointer.parent.exists())

    def test_fact_needs_its_fields(self):
        self.write("memory/facts.md", "# Facts\n\n## F-001 X\n\nFact: y\nSources: none\n")
        out = self.harness().stdout
        self.assertIn("F-001: missing 'Recheck when:'", out)
        self.assertIn("F-001: Sources has no link", out)


class Install(Repository):
    def files(self):
        return {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file() and ".git" not in p.parts}

    def test_second_run_changes_nothing(self):
        before = self.files()
        self.assertIn("0 to write, 0 to remove", self.install().stdout)
        self.assertEqual(self.files(), before)

    def test_edited_file_stops_everything(self):
        self.write(".agents/skills/why/SKILL.md", "mine")
        (self.root / ".agents/skills/reflect/SKILL.md").unlink()
        before = self.files()
        result = self.install()
        self.assertEqual(result.returncode, 1)
        self.assertIn("why/SKILL.md: edited since it was installed", result.stdout)
        self.assertEqual(self.files(), before)

    def test_old_version_is_updated_and_dropped_files_are_removed(self):
        lock_path = self.root / "harness.lock"
        lock = json.loads(lock_path.read_text())
        for name in (".agents/skills/why/SKILL.md", ".agents/skills/gone/SKILL.md"):
            text = f"---\nname: {name.split('/')[2]}\ndescription: old\n---\n"
            lock["files"][name] = harness_hash(self.write(name, text))
        lock_path.write_text(json.dumps(lock))
        self.harness("--sync")
        self.assertIn("1 to write, 1 to remove", self.install().stdout)
        self.assertFalse((self.root / ".agents/skills/gone").exists())
        self.assertFalse((self.root / ".claude/skills/gone").exists())
        self.assertEqual(self.harness().returncode, 0, self.harness().stdout)

    def test_keeps_the_projects_own_skill_and_remembers_it(self):
        self.write("harness.lock", '{"files": {}}')
        own = self.write(".agents/skills/why/SKILL.md", "---\nname: why\ndescription: ours\n---\n")
        self.assertIn("already has its own version", self.install().stdout)
        for _ in range(2):
            self.assertEqual(self.install("--without", "why").returncode, 0)
            self.assertIn("ours", own.read_text())
        self.assertEqual(self.install().returncode, 0)

    def test_pack_is_remembered(self):
        self.install("--pack", "laravel")
        self.install()
        self.assertTrue((self.root / ".agents/skills/safe-migration/SKILL.md").is_file())
        self.assertEqual(self.harness().returncode, 0, self.harness().stdout)


class Guard(unittest.TestCase):
    guards = [{"block": ["artisan test", "composer test", "phpunit"],
               "unless": ["--filter", "**/*Test.php", "**/tests/*/*"]}]

    def test_commands(self):
        for command, blocked in {
            "php artisan test": True,
            "cd app && php artisan test --stop-on-failure": True,
            "(cd app && composer test)": True,
            "vendor\\bin\\phpunit.bat tests/Feature/": True,
            "php artisan test; echo --filter=X": True,
            "php artisan test --filter=Login": False,
            "php artisan test ./tests/Feature/LoginTest.php": False,
            "vendor/bin/phpunit tests/Feature/Orders/": False,
            'git commit -m "run php artisan test"': False,
            "php artisan migrate": False,
        }.items():
            with self.subTest(command):
                self.assertEqual(guard_commands.blocked_by(command, self.guards) is not None, blocked)


class Kit(unittest.TestCase):
    def test_patterns(self):
        for path, patterns, expected in (
            ("src/a.ts", ["src/**/*.ts"], True), ("src/x/y/a.ts", ["src/**/*.ts"], True),
            ("src/x/a.ts", ["src/*.ts"], False), ("srcs/a.ts", ["src/**"], False),
            ("a.blade.php", ["**/*.php", "!**/*.blade.php"], False),
        ):
            with self.subTest(path=path, patterns=patterns):
                self.assertEqual(harness_lib.matches(path, patterns), expected)

    def test_documents_name_every_principle_and_skill(self):
        adapt, template = (KIT / "ADAPT.md").read_text("utf-8"), (KIT / "templates/harness.toml").read_text("utf-8")
        for name in PRINCIPLES:
            self.assertIn(f"| `{name}` |", adapt)
            self.assertIn(f"\n{name} = ", template)
        self.assertEqual(len(re.findall(r"^\| `[a-z-]+` \|", adapt, re.M)), len(PRINCIPLES))
        rules = (KIT / "core/skills/README.md").read_text("utf-8")
        for skill in (KIT / "core/skills").glob("*/SKILL.md"):
            self.assertIn(f"`{skill.parent.name}`", rules)


def harness_hash(path):
    from check_harness import file_hash
    return file_hash(path.read_bytes())


if __name__ == "__main__":
    unittest.main()
