"""tests for the bean check, the PostToolUse hook in src/agents/.claude/hooks.

the hook runs straight from the repo with a scratch HOME and beans dir, and the
real senzu, the way claude code runs it after a Write or Edit. it stays quiet
unless the write lands under the beans dir and `senzu check` fails, and then it
hands the failure back to the agent (rfc 0002 §2.2).
"""
import json
import os
import shutil
import subprocess
import tempfile
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
HOOK = os.path.join(ROOT, "src", "agents", ".claude", "hooks", "bean-check")
SETTINGS = os.path.join(ROOT, "guardrails", "settings.json")
GOOD_BEAN = {"schema": 2, "slug": "seeded", "title": "a seeded bean", "phase": "ground", "priority": "low", "next": {"text": "nothing"}}


def no_senzu_path(home):
    """a PATH dir with sh, jq and realpath, and no senzu."""
    bare = os.path.join(home, "bin")
    os.makedirs(bare)
    for tool in ("sh", "jq", "realpath"):
        os.symlink(shutil.which(tool), os.path.join(bare, tool))
    return bare


class BeanCheck(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = os.path.realpath(tmp.name)
        self.beans = os.path.join(self.home, "beans")
        self.bean = os.path.join(self.beans, "seeded.json")
        os.makedirs(self.beans)
        self.env = {"HOME": self.home, "PATH": os.environ.get("PATH", "/usr/bin:/bin"), "SENZU_BEANS": self.beans}

    def seed(self, text):
        with open(self.bean, "w") as f:
            f.write(text)

    def hook(self, path, tool="Write", env=None):
        call = json.dumps({"hook_event_name": "PostToolUse", "tool_name": tool, "tool_input": {"file_path": path}})
        return subprocess.run([HOOK], input=call, env={**self.env, **(env or {})}, capture_output=True, text=True, timeout=30)

    def assertQuiet(self, result):
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout + result.stderr, "")

    def test_a_good_bean_write_is_quiet(self):
        self.seed(json.dumps(GOOD_BEAN))
        self.assertQuiet(self.hook(self.bean))

    def test_a_bad_bean_write_comes_back_red(self):
        self.seed('{"schema": 2, "slug": "seeded"')
        result = self.hook(self.bean, tool="Edit")
        # exit 2 is the one code that hands stderr back to the agent
        self.assertEqual(result.returncode, 2)
        self.assertIn("seeded.json", result.stderr)

    def test_a_write_outside_the_beans_dir_is_quiet(self):
        # a bad bean sits in the store, but this write didn't touch it
        self.seed('{"schema": 2, "slug": "seeded"')
        self.assertQuiet(self.hook(os.path.join(self.home, "notes.md")))

    def test_a_sibling_of_the_beans_dir_is_quiet(self):
        # beans-old/ shares the prefix, but isn't the store
        self.seed('{"schema": 2, "slug": "seeded"')
        os.makedirs(self.beans + "-old")
        self.assertQuiet(self.hook(self.beans + "-old/seeded.json"))

    def test_a_beans_dir_spelled_another_way_still_matches(self):
        self.seed('{"schema": 2, "slug": "seeded"')
        link = os.path.join(self.home, "link")
        os.symlink(self.beans, link)
        os.makedirs(os.path.join(self.home, "other"))
        for beans, path in (
            (self.beans + "/", self.bean),
            (link, self.bean),
            (self.beans, os.path.join(link, "seeded.json")),
            (self.beans, os.path.join(self.home, "other", "..", "beans", "seeded.json")),
        ):
            with self.subTest(beans=beans, path=path):
                self.assertEqual(self.hook(path, env={"SENZU_BEANS": beans}).returncode, 2)

    def test_a_write_it_cannot_read_says_so(self):
        # quiet here would look like a bean that passed
        result = self.hook(None)
        self.assertEqual(result.returncode, 1)
        self.assertIn("unchecked", result.stderr)

    def test_no_senzu_says_so_without_blaming_the_bean(self):
        # exit 2 here would tell the agent its bean is bad after every write
        self.seed(json.dumps(GOOD_BEAN))
        result = self.hook(self.bean, env={"PATH": no_senzu_path(self.home)})
        self.assertEqual(result.returncode, 1)
        self.assertIn("unchecked", result.stderr)

    def test_settings_run_it_after_write_and_edit(self):
        with open(SETTINGS) as f:
            groups = json.load(f)["hooks"]["PostToolUse"]
        wired = [g["matcher"] for g in groups for h in g["hooks"] if h["command"].endswith("/.claude/hooks/bean-check")]
        self.assertEqual(len(wired), 1, "want bean-check wired once")
        self.assertEqual(set(wired[0].split("|")), {"Write", "Edit"})


if __name__ == "__main__":
    unittest.main()
