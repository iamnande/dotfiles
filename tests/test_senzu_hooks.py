"""tests for senzu's pre-commit and commit-msg hooks in src/git/.config/git/hooks/senzu.

each hook runs straight from the repo, against a scratch repo and a bare env,
the way git runs it before a commit. only the forge clone test commits, in a
scratch home. the seeded secret is built at runtime, so this file never holds
one.
"""
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
HOOKS = os.path.join(ROOT, "src", "git", ".config", "git", "hooks", "senzu")
HOOK = os.path.join(HOOKS, "pre-commit")
MSG_HOOK = os.path.join(HOOKS, "commit-msg")
FORGE_HOOKS = os.path.join(ROOT, "src", "agents", ".claude", "hooks", "forge")
SECRET = "ghp_" + hashlib.sha256(b"a seeded secret").hexdigest()[:36]
# a gitleaks config that waves every github token through
ALLOW_ALL = "[extend]\nuseDefault = true\n[allowlist]\nregexes = ['''ghp_''']\n"


def no_gitleaks_path(home):
    """a PATH dir with git and sh, and no gitleaks."""
    bare = os.path.join(home, "bin")
    os.makedirs(bare)
    for tool in ("git", "sh"):
        os.symlink(shutil.which(tool), os.path.join(bare, tool))
    return bare


class PreCommit(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = os.path.realpath(tmp.name)
        self.repo = os.path.join(self.home, "repo")
        self.env = {"HOME": self.home, "PATH": os.environ.get("PATH", "/usr/bin:/bin")}
        os.makedirs(self.repo)
        self.git("init", "-q")
        self.write("clean.md", "nothing to see here\n")
        self.write("secret.md", f'token = "{SECRET}"\n')

    def git(self, *args, env=None):
        subprocess.run(["git", *args], cwd=self.repo, env={**self.env, **(env or {})}, check=True, capture_output=True)

    def write(self, name, text):
        with open(os.path.join(self.repo, name), "w") as f:
            f.write(text)

    def hook(self, env=None):
        return subprocess.run([HOOK], cwd=self.repo, env={**self.env, **(env or {})}, capture_output=True, text=True, timeout=60)

    def test_a_staged_secret_blocks(self):
        self.git("add", "secret.md")
        self.assertNotEqual(self.hook().returncode, 0)

    def test_a_secret_in_the_index_git_commit_paths_uses_blocks(self):
        # `git commit -- <file>` builds a temporary index and hands it to the hook
        index = {"GIT_INDEX_FILE": os.path.join(self.home, "commit-index")}
        self.git("update-index", "--add", "secret.md", env=index)
        self.assertNotEqual(self.hook(env=index).returncode, 0)

    def test_clean_staged_files_pass(self):
        os.remove(os.path.join(self.repo, "secret.md"))
        self.git("add", "clean.md")
        p = self.hook()
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)

    def test_a_secret_only_in_the_worktree_passes(self):
        # the staged copy is clean; the secret is an edit nobody staged
        self.git("add", "clean.md")
        self.write("clean.md", f'token = "{SECRET}"\n')
        self.assertEqual(self.hook().returncode, 0)

    def test_no_gitleaks_blocks(self):
        self.git("add", "clean.md")
        p = self.hook(env={"PATH": no_gitleaks_path(self.home)})
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("gitleaks isn't installed", p.stderr)

    def test_a_found_secret_stays_out_of_the_output(self):
        self.git("add", "secret.md")
        p = self.hook()
        self.assertIn("secret.md", p.stdout + p.stderr)
        self.assertNotIn(SECRET, p.stdout + p.stderr)

    def test_the_hook_is_executable(self):
        # git skips a hook it can't execute, and the commit goes through unscanned
        self.assertTrue(os.access(HOOK, os.X_OK))

    # each of these would wave the secret through an unpinned gitleaks

    def test_an_inline_gitleaks_allow_still_blocks(self):
        self.write("secret.md", f'token = "{SECRET}" # gitleaks:allow\n')
        self.git("add", "secret.md")
        self.assertNotEqual(self.hook().returncode, 0)

    def test_a_gitleaksignore_in_the_repo_blocks(self):
        self.write(".gitleaksignore", "secret.md:github-pat:1\n")
        self.git("add", "secret.md")
        p = self.hook()
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("the owner decides", p.stderr)

    def test_a_gitleaks_toml_in_the_repo_still_blocks(self):
        self.write(".gitleaks.toml", ALLOW_ALL)
        self.git("add", "secret.md")
        self.assertNotEqual(self.hook().returncode, 0)

    def test_a_gitleaks_config_in_the_env_still_blocks(self):
        self.write("allow.toml", ALLOW_ALL)
        self.git("add", "secret.md")
        for env in ({"GITLEAKS_CONFIG": os.path.join(self.repo, "allow.toml")}, {"GITLEAKS_CONFIG_TOML": ALLOW_ALL}):
            with self.subTest(env=list(env)):
                self.assertNotEqual(self.hook(env=env).returncode, 0)


class CommitMsg(unittest.TestCase):
    """commit-msg scans the message file git hands it, from the repo root."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = os.path.realpath(tmp.name)
        self.env = {"HOME": self.home, "PATH": os.environ.get("PATH", "/usr/bin:/bin")}
        self.msg = os.path.join(self.home, "COMMIT_EDITMSG")

    def write(self, name, text):
        with open(os.path.join(self.home, name), "w") as f:
            f.write(text)

    def hook(self, message, env=None):
        self.write("COMMIT_EDITMSG", message)
        return subprocess.run([MSG_HOOK, self.msg], cwd=self.home, env={**self.env, **(env or {})}, capture_output=True, text=True, timeout=60)

    def test_a_secret_in_the_message_blocks(self):
        self.assertNotEqual(self.hook(f"chore(beans): token {SECRET}\n").returncode, 0)

    def test_a_clean_message_passes(self):
        p = self.hook("chore(beans): water the beans\n")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)

    def test_no_gitleaks_blocks(self):
        p = self.hook("chore(beans): water the beans\n", env={"PATH": no_gitleaks_path(self.home)})
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("gitleaks isn't installed", p.stderr)

    def test_a_found_secret_stays_out_of_the_output(self):
        p = self.hook(f"chore(beans): token {SECRET}\n")
        self.assertNotIn(SECRET, p.stdout + p.stderr)

    def test_the_hook_is_executable(self):
        self.assertTrue(os.access(MSG_HOOK, os.X_OK))

    # each of these would wave the secret through an unpinned gitleaks

    def test_an_inline_gitleaks_allow_still_blocks(self):
        self.assertNotEqual(self.hook(f"chore(beans): token {SECRET} gitleaks:allow\n").returncode, 0)

    def test_a_gitleaksignore_in_the_repo_blocks(self):
        self.write(".gitleaksignore", ":github-pat:1\n")
        p = self.hook(f"chore(beans): token {SECRET}\n")
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("the owner decides", p.stderr)

    def test_a_gitleaks_toml_in_the_repo_still_blocks(self):
        self.write(".gitleaks.toml", ALLOW_ALL)
        self.assertNotEqual(self.hook(f"chore(beans): token {SECRET}\n").returncode, 0)

    def test_a_gitleaks_config_in_the_env_still_blocks(self):
        self.write("allow.toml", ALLOW_ALL)
        for env in ({"GITLEAKS_CONFIG": os.path.join(self.home, "allow.toml")}, {"GITLEAKS_CONFIG_TOML": ALLOW_ALL}):
            with self.subTest(env=list(env)):
                self.assertNotEqual(self.hook(f"chore(beans): token {SECRET}\n", env=env).returncode, 0)


class PrePush(unittest.TestCase):
    """the forge clones' pre-push hook, handed a remote and its refs the way git does."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = os.path.realpath(tmp.name)
        self.env = {"HOME": self.repo, "PATH": os.environ.get("PATH", "/usr/bin:/bin")}
        self.git("init", "-q")
        for key, value in (("user.name", "x"), ("user.email", "x@x.invalid"), ("forge.url", "https://forge.invalid/")):
            self.git("config", key, value)

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.repo, env=self.env, check=True, capture_output=True, text=True).stdout.strip()

    def commit(self, text):
        with open(os.path.join(self.repo, "a.md"), "w") as f:
            f.write(text)
        self.git("add", "a.md")
        self.git("commit", "-q", "-m", "x")
        return self.git("rev-parse", "HEAD")

    def push(self, new, url="https://forge.invalid/me/x.git"):
        hook = os.path.join(FORGE_HOOKS, "pre-push")
        refs = f"refs/heads/x {new} refs/heads/x {'0' * 40}\n"
        return subprocess.run([hook, "origin", url], input=refs, cwd=self.repo, env=self.env, capture_output=True, text=True, timeout=60)

    def test_a_clean_push_passes(self):
        p = self.push(self.commit("hi\n"))
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)

    def test_a_secret_in_any_pushed_commit_blocks(self):
        # the last commit takes it out again, but the one before still holds it
        self.commit(f'token = "{SECRET}"\n')
        p = self.push(self.commit("hi\n"))
        self.assertIn("a secret in the commits", p.stderr)
        self.assertNotIn(SECRET, p.stdout + p.stderr)
        self.assertEqual(p.returncode, 1)

    def test_a_push_to_anywhere_else_blocks(self):
        new = self.commit("hi\n")
        for url in ("git@github.com:me/x.git", "https://forge.invalid.example.com/x"):
            with self.subTest(url=url):
                self.assertIn("isn't on the private forge", self.push(new, url).stderr)

    def test_a_branch_delete_blocks(self):
        self.assertIn("deleting a branch", self.push("0" * 40).stderr)


class Wiring(unittest.TestCase):
    """senzu's gitconfig reaches senzu alone. no repo nested in it or beside it
    gets the hook, or the agent's key and author. the agents' forge clones get
    theirs from a config on the machine, and nothing here knows of them.
    """

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = os.path.realpath(tmp.name)
        self.env = {"HOME": self.home, "PATH": os.environ.get("PATH", "/usr/bin:/bin"), "GIT_CONFIG_NOSYSTEM": "1"}
        for name in (".gitconfig", ".gitconfig-iamnande", ".gitconfig-iamnande-senzu"):
            os.symlink(os.path.join(ROOT, "src", "git", name), os.path.join(self.home, name))
        self.senzu = os.path.join(self.home, "src", "iamnande", "senzu")

    def git(self, repo, *args):
        os.makedirs(repo, exist_ok=True)
        subprocess.run(["git", "init", "-q", repo], env=self.env, check=True, capture_output=True)
        p = subprocess.run(["git", "-C", repo, *args], env=self.env, check=True, capture_output=True, text=True)
        return p.stdout.strip()

    def hooks_path(self, repo):
        return os.path.normpath(os.path.join(repo, self.git(repo, "rev-parse", "--git-path", "hooks")))

    def test_senzu_uses_the_hook(self):
        self.assertEqual(self.hooks_path(self.senzu), os.path.join(self.home, ".config", "git", "hooks", "senzu"))

    def test_a_repo_nested_in_senzu_keeps_its_own_hooks(self):
        self.hooks_path(self.senzu)
        nested = os.path.join(self.senzu, "references", "nested")
        self.assertEqual(self.hooks_path(nested), os.path.join(nested, ".git", "hooks"))

    def test_a_sibling_repo_keeps_its_own_hooks(self):
        sibling = os.path.join(self.home, "src", "iamnande", "senzu-rs")
        self.assertEqual(self.hooks_path(sibling), os.path.join(sibling, ".git", "hooks"))

    def forge_clone(self):
        """a clone that loads a machine's forge config, with the hooks claude-guard.json names."""
        with open(os.path.join(ROOT, "src", "agents", ".claude", "hooks", "claude-guard.json")) as f:
            forge = json.load(f)["forge"]
        config = os.path.join(self.home, "forge.gitconfig")
        with open(config, "w") as f:
            f.write(f"[user]\n\tname = agent\n\temail = {forge['email']}\n[commit]\n\tgpgSign = false\n[core]\n\thooksPath = {forge['hooks']}\n")
        os.makedirs(os.path.join(self.home, ".claude"))
        os.symlink(os.path.dirname(FORGE_HOOKS), os.path.join(self.home, ".claude", "hooks"))
        clone = os.path.join(self.home, "src", "iamnande", "forge", "dotfiles")
        self.git(clone, "config", "include.path", config)
        return clone

    def test_git_knows_nothing_of_the_forge(self):
        # only an agent's clone loads the forge config, so the owner's git never changes for it
        clone = os.path.join(self.home, "src", "iamnande", "forge", "dotfiles")
        owner = os.path.join(self.home, "src", "iamnande", "dotfiles")
        self.assertEqual(self.git(clone, "config", "--global", "--includes", "--list"), self.git(owner, "config", "--global", "--includes", "--list"))

    def test_the_forge_email_is_senzus(self):
        self.assertEqual(self.git(self.forge_clone(), "config", "user.email"), self.git(self.senzu, "config", "user.email"))

    def test_a_secret_cant_be_committed_in_a_forge_clone(self):
        clone = self.forge_clone()
        for name, text in (("fine.md", "hi\n"), ("secret.md", f'token = "{SECRET}"\n')):
            with open(os.path.join(clone, name), "w") as f:
                f.write(text)
            self.git(clone, "add", name)
            if name == "fine.md":
                self.git(clone, "commit", "-q", "-m", "x")
                continue
            p = subprocess.run(["git", "-C", clone, "commit", "-q", "-m", "x"], env=self.env, capture_output=True, text=True)
            self.assertNotEqual(p.returncode, 0)
            self.assertEqual(self.git(clone, "rev-list", "--count", "HEAD"), "1")

    def test_a_repo_nested_in_senzu_keeps_the_owners_key_and_author(self):
        owner = os.path.join(self.home, "src", "iamnande", "dotfiles")
        nested = os.path.join(self.senzu, "references", "nested")
        for key in ("user.signingKey", "user.email", "user.name"):
            with self.subTest(key=key):
                # senzu differs, so a match below can't be a config that never splits
                self.assertNotEqual(self.git(self.senzu, "config", key), self.git(owner, "config", key))
                self.assertEqual(self.git(nested, "config", key), self.git(owner, "config", key))


if __name__ == "__main__":
    unittest.main()
