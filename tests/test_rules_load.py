"""tests for the rules-load warning, the SessionStart hook in guardrails/settings.json.

the hook is one shell line, so each test pulls it out of settings.json and runs
it under sh with a scratch HOME, the way claude code runs it at session start.
it stays quiet when ~/.claude/CLAUDE.md resolves to ~/.config/AGENTS.md and that
has something in it, and warns both of us otherwise (rfc 0002 §2.2). the files it
loads from are kept from agent edits too (rfc 0001 §2.3).
"""
import json
import os
import subprocess
import tempfile
import unittest

SETTINGS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "guardrails", "settings.json")


def session_start_command():
    """the one SessionStart command in guardrails/settings.json."""
    with open(SETTINGS) as f:
        groups = json.load(f)["hooks"]["SessionStart"]
    commands = [hook["command"] for group in groups for hook in group["hooks"]]
    if len(commands) != 1:
        raise AssertionError(f"want one SessionStart command, found {len(commands)}")
    return commands[0]


class RulesLoad(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = os.path.realpath(tmp.name)
        os.makedirs(os.path.join(self.home, ".claude"))
        os.makedirs(os.path.join(self.home, ".config"))
        self.claude_md = os.path.join(self.home, ".claude", "CLAUDE.md")
        self.agents_md = os.path.join(self.home, ".config", "AGENTS.md")

    def write_agents_md(self):
        with open(self.agents_md, "w") as f:
            f.write("# global agent instructions\n")

    def hook(self):
        env = {"HOME": self.home, "PATH": os.environ.get("PATH", "/usr/bin:/bin")}
        return subprocess.run(["sh", "-c", session_start_command()], env=env, capture_output=True, text=True, timeout=10)

    def assertWarns(self, result):
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotEqual(result.stdout, "", "no warning")
        out = json.loads(result.stdout)
        self.assertIn("CLAUDE.md", out["systemMessage"])
        self.assertEqual(out["hookSpecificOutput"]["hookEventName"], "SessionStart")
        self.assertIn("AGENTS.md", out["hookSpecificOutput"]["additionalContext"])
        self.assertIn("start no work", out["hookSpecificOutput"]["additionalContext"])

    def test_the_link_stow_makes_is_quiet(self):
        self.write_agents_md()
        os.symlink("../.config/AGENTS.md", self.claude_md)
        result = self.hook()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "")

    def test_a_missing_claude_md_warns(self):
        # what bit us before a98545e: the link wasn't in the repo at all
        self.write_agents_md()
        self.assertWarns(self.hook())

    def test_a_broken_link_warns(self):
        os.symlink("../.config/AGENTS.md", self.claude_md)
        self.assertWarns(self.hook())

    def test_an_empty_agents_md_warns(self):
        # the link resolves, so only the size gives it away
        open(self.agents_md, "w").close()
        os.symlink("../.config/AGENTS.md", self.claude_md)
        self.assertWarns(self.hook())

    def test_agents_cannot_edit_the_live_rules(self):
        # an edit to any of these is live in the next session, with no install
        with open(SETTINGS) as f:
            deny = json.load(f)["permissions"]["deny"]
        for path in ("~/.claude/CLAUDE.md", "~/.config/AGENTS.md", "~/.claude/agents/**", "~/.claude/skills/**", "~/.claude/hooks/**", "~/src/iamnande/dotfiles/src/agents/**"):
            with self.subTest(path=path):
                self.assertIn(f"Edit({path})", deny)

    def test_a_copy_of_agents_md_warns(self):
        # a copy loads today's rules and silently misses every later change
        self.write_agents_md()
        with open(self.claude_md, "w") as f:
            f.write("# global agent instructions\n")
        self.assertWarns(self.hook())


if __name__ == "__main__":
    unittest.main()
