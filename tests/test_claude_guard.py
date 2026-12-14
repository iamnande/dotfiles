"""tests for claude-guard, the PreToolUse hook in src/agents/.claude/hooks.

each test hands the guard one command, the way claude code does, and checks
that it blocks (exit 2, and why) or lets it through (exit 0). the guard and git
run with a scratch HOME and a bare env, so nothing here reads the real config
or touches a real repo, and nothing ever commits.
"""
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
GUARD = os.path.join(ROOT, "src", "agents", ".claude", "hooks", "claude-guard")
AGENT_PATHS = ["beans/", "memory/", "references/"]
OVERRIDE = "0002 §2.7 overrides"
ENV = "GIT_DIR-style env"
OUTSIDE = "outside a state repo"
REWRITE = "writes history in a state repo"
BROKEN = "claude-guard.json is broken"
REFORM = "fix it and retry"
MAKES = "makes commits"
PUSHES = "pushes are the user's"
FORGE = "https://forge.invalid/"
AGENT = "agent@x.invalid"


class Guard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.home = os.path.realpath(cls.tmp.name)
        cls.env = {"HOME": cls.home, "PATH": os.environ.get("PATH", "/usr/bin:/bin")}
        cls.state = os.path.join(cls.home, "src", "state")
        cls.code = os.path.join(cls.home, "src", "code")
        cls.nested = os.path.join(cls.state, "references", "nested")
        for repo in (cls.state, cls.code, cls.nested):
            os.makedirs(repo)
            cls.git(repo, "init", "-q")
        for f in ("beans/a.json", "beans/b.json", "memory/m.md", "README.md", "vault/v.md", "references/nested/n.md"):
            path = os.path.join(cls.state, f)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            open(path, "w").close()
        cls.git(cls.state, "config", "alias.ci", "commit")
        cls.git(cls.state, "config", "alias.fix", "commit --amend")
        cls.git(cls.state, "config", "alias.shci", "!git commit -m x -- beans/a.json")
        cls.git(cls.code, "config", "alias.up", "pull --rebase --autostash")
        cls.config_path = os.path.join(cls.home, ".claude", "hooks", "claude-guard.json")
        os.makedirs(os.path.dirname(cls.config_path))
        # the owner is who commits, unless a clone loads the machine's forge config
        for key, value in (("user.name", "owner"), ("user.email", "owner@x.invalid")):
            cls.git(cls.home, "config", "--global", key, value)
        cls.forge_gitconfig = os.path.join(cls.home, "forge.gitconfig")
        os.makedirs(os.path.join(cls.home, "hooks"))
        for hook in ("pre-commit", "pre-push"):
            path = os.path.join(cls.home, "hooks", hook)
            with open(path, "w") as f:
                f.write("#!/bin/sh\n")
            os.chmod(path, 0o755)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    @classmethod
    def git(cls, repo, *args):
        subprocess.run(["git", "-C", repo, *args], env=cls.env, check=True, capture_output=True)

    def setUp(self):
        self.path = GUARD
        self.config({"state_repos": [{"path": "~/src/state", "agent_paths": AGENT_PATHS}]})

    def config(self, data):
        """write claude-guard.json: a dict as json, a str as is, None removes it."""
        if data is None:
            os.remove(self.config_path)
            return
        with open(self.config_path, "w") as f:
            f.write(data if isinstance(data, str) else json.dumps(data))

    def agent_paths(self, *paths):
        self.config({"state_repos": [{"path": "~/src/state", "agent_paths": list(paths)}]})

    def guard(self, cmd, cwd=None, env=None):
        hook_input = json.dumps({"tool_input": {"command": cmd}, "cwd": cwd or self.state})
        return subprocess.run([self.path], input=hook_input, env={**self.env, **(env or {})}, capture_output=True, text=True, timeout=30)

    def allowed(self, cmd, cwd=None, env=None):
        p = self.guard(cmd, cwd, env)
        self.assertEqual(p.returncode, 0, f"{cmd!r} was blocked: {p.stderr}")

    def blocked(self, cmd, says, cwd=None, env=None):
        p = self.guard(cmd, cwd, env)
        self.assertEqual(p.returncode, 2, f"{cmd!r} went through")
        self.assertIn(says, p.stderr)

    # an agent commit in the state repo, in the one shape it may take

    def test_commit_one_agent_file(self):
        self.allowed("git commit -m 'beans: a' -- beans/a.json")

    def test_commit_files_relative_to_a_subdir(self):
        self.allowed("git commit -m x -- a.json ../memory/m.md", cwd=os.path.join(self.state, "beans"))

    def test_commit_with_dash_C(self):
        self.allowed("git -C src/state commit -m x -- beans/a.json", cwd=self.home)

    def test_commit_after_cd_and_add(self):
        self.allowed("cd src/state && git add beans/b.json && git commit -q -m x -- beans/b.json", cwd=self.home)

    def test_commit_message_from_a_file(self):
        self.allowed("git commit -F /tmp/msg -- beans/a.json")

    def test_commit_a_deleted_file(self):
        self.allowed("git commit -m x -- beans/gone.json")

    def test_commit_message_may_name_git_env(self):
        self.allowed("git commit -m 'GIT_AUTHOR_NAME and GIT_DIR stay blocked' -- beans/a.json")

    def test_commit_through_an_alias(self):
        self.allowed("git ci -m x -- beans/a.json")

    def test_nested_repo_under_an_agent_path_isnt_config(self):
        self.allowed("git commit -m x -- beans/a.json")

    # where a commit may happen

    def test_commit_in_a_code_repo(self):
        self.blocked("git commit -m x -- beans/a.json", OUTSIDE, cwd=self.code)

    def test_commit_in_a_repo_nested_in_the_state_repo(self):
        self.blocked("git commit -m x -- n.md", OUTSIDE, cwd=self.nested)

    def test_commit_with_no_config(self):
        self.config(None)
        self.blocked("git commit -m x -- beans/a.json", OUTSIDE)

    def test_commit_in_a_dir_the_guard_cant_resolve(self):
        self.blocked("cd $SOMEWHERE && git commit -m x -- beans/a.json", "can't resolve")

    def test_commit_tree(self):
        self.blocked("git commit-tree HEAD^{tree} -m x", "commit-tree", cwd=self.code)

    # which files it may take

    def test_commit_without_paths(self):
        self.blocked("git commit -m x", "another session's staging")

    def test_commit_without_a_message(self):
        self.blocked("git commit -- beans/a.json", "no -m")

    def test_commit_outside_the_agent_paths(self):
        self.blocked("git commit -m x -- README.md", "isn't under an agent path")

    def test_commit_the_owners_vault(self):
        self.blocked("git commit -m x -- vault/v.md", "isn't under an agent path")

    def test_commit_climbing_out_of_an_agent_path(self):
        self.blocked("git commit -m x -- beans/../README.md", "isn't under an agent path")

    def test_commit_outside_the_repo(self):
        self.blocked("git commit -m x -- ../code/c.md", "outside the state repo")

    def test_commit_a_directory(self):
        self.blocked("git commit -m x -- beans/", "is a directory")

    def test_commit_a_whole_agent_path(self):
        self.blocked("git commit -m x -- beans", "is a directory")

    def test_commit_a_glob(self):
        self.blocked("git commit -m x -- 'beans/*.json'", "no globs")

    def test_commit_pathspec_magic(self):
        self.blocked("git commit -m x -- ':(top)beans/a.json'", "no globs")

    def test_commit_claude_settings_under_an_agent_path(self):
        self.blocked("git commit -m x -- memory/.claude/settings.json", "never an agent path")

    def test_commit_skills_under_an_agent_path(self):
        self.blocked("git commit -m x -- beans/skills/s.md", "never an agent path")

    def test_commit_claude_md_under_an_agent_path(self):
        self.blocked("git commit -m x -- memory/CLAUDE.md", "never an agent path")

    def test_commit_agents_md_under_an_agent_path(self):
        self.blocked("git commit -m x -- beans/AGENTS.md", "never an agent path")

    def test_commit_into_a_git_dir(self):
        self.blocked("git commit -m x -- beans/.git/config", "never an agent path")

    def test_commit_with_an_unknown_flag_can_be_fixed(self):
        self.blocked("git commit -a -m x -- beans/a.json", REFORM)

    # the overrides 0002 §2.7 names, one test each

    def test_override_dash_c(self):
        self.blocked("git -c user.name=x commit -m x -- beans/a.json", OVERRIDE)

    def test_override_config_env(self):
        self.blocked("git --config-env=user.name=NAME commit -m x -- beans/a.json", OVERRIDE)

    def test_override_git_dir_flag(self):
        self.blocked("git --git-dir=.git commit -m x -- beans/a.json", OVERRIDE)

    def test_override_author(self):
        self.blocked("git commit --author='x <x@x>' -m x -- beans/a.json", OVERRIDE)

    def test_override_dash_S(self):
        self.blocked("git commit -S -m x -- beans/a.json", OVERRIDE)

    def test_override_dash_S_with_a_key(self):
        self.blocked("git commit -Sabc123 -m x -- beans/a.json", OVERRIDE)

    def test_override_gpg_sign(self):
        self.blocked("git commit --gpg-sign=abc123 -m x -- beans/a.json", OVERRIDE)

    def test_override_no_gpg_sign(self):
        self.blocked("git commit --no-gpg-sign -m x -- beans/a.json", OVERRIDE)

    def test_override_no_verify(self):
        self.blocked("git commit --no-verify -m x -- beans/a.json", OVERRIDE)

    def test_override_dash_n(self):
        self.blocked("git commit -n -m x -- beans/a.json", OVERRIDE)

    def test_override_amend(self):
        self.blocked("git commit --amend -m x -- beans/a.json", OVERRIDE)

    def test_override_amend_through_an_alias(self):
        self.blocked("git fix -m x -- beans/a.json", OVERRIDE)

    def test_override_shell_alias_under_dash_c(self):
        self.blocked("git -c user.name=x shci", "shell alias")

    def test_override_author_env(self):
        self.blocked("GIT_AUTHOR_NAME=x git commit -m x -- beans/a.json", ENV)

    def test_override_committer_env(self):
        self.blocked("env GIT_COMMITTER_EMAIL=x@x git commit -m x -- beans/a.json", ENV)

    def test_override_config_env_var(self):
        self.blocked("export GIT_CONFIG_GLOBAL=/dev/null && git commit -m x -- beans/a.json", ENV)

    def test_override_env_set_without_an_equals(self):
        self.blocked("read GIT_AUTHOR_NAME <<< x; export GIT_AUTHOR_NAME; git commit -m x -- beans/a.json", ENV)

    def test_override_git_dir_env(self):
        self.blocked("GIT_DIR=../code/.git git commit -m x -- beans/a.json", ENV)

    def test_override_env_the_session_inherited(self):
        self.blocked("git commit -m x -- beans/a.json", ENV, env={"GIT_AUTHOR_EMAIL": "x@x"})

    def test_commit_fed_by_xargs(self):
        self.blocked("echo beans/a.json | xargs git commit -m x --", "fed by xargs")

    def test_override_repo_config(self):
        # a `git config` lasts past its command, so the guard reads the config at commit time
        for key, value in (("core.hooksPath", "/dev/null"), ("user.email", "x@x"), ("user.signingKey", "~/k"),
                           ("commit.gpgSign", "false"), ("gpg.ssh.program", "/bin/true"), ("include.path", "/tmp/x"),
                           ("includeIf.gitdir:/.path", "/tmp/x")):
            with self.subTest(key=key):
                self.git(self.state, "config", key, value)
                try:
                    self.blocked("git commit -m x -- beans/a.json", OVERRIDE)
                finally:
                    self.git(self.state, "config", "--unset", key)

    def test_override_worktree_config(self):
        self.git(self.state, "config", "extensions.worktreeConfig", "true")
        self.addCleanup(self.git, self.state, "config", "--unset", "extensions.worktreeConfig")
        self.git(self.state, "config", "--worktree", "core.hooksPath", "/dev/null")
        self.addCleanup(self.git, self.state, "config", "--worktree", "--unset", "core.hooksPath")
        self.blocked("git commit -m x -- beans/a.json", OVERRIDE)

    # commits made any other way, everywhere (0001 §2.3)

    def test_commit_makers(self):
        for cmd in ("git cherry-pick --no-gpg-sign abc123", "git -c commit.gpgSign=false revert HEAD", "git am x.patch",
                    "git rebase main", "git merge other", "git merge --no-ff -m x other", "git pull", "git pull --rebase",
                    "git fast-import", "git filter-branch --tree-filter true", "git filter-repo --path x",
                    "git subtree add --prefix=x ../state main"):
            with self.subTest(cmd=cmd):
                self.blocked(cmd, MAKES, cwd=self.code)

    def test_commit_makers_through_an_alias(self):
        self.blocked("git up", MAKES, cwd=self.code)

    # history writes in the state repo stay the owner's

    def test_state_rebase(self):
        self.blocked("git rebase main", REWRITE)

    def test_state_reset(self):
        self.blocked("git reset --hard HEAD", REWRITE)

    def test_state_update_ref(self):
        self.blocked("git update-ref refs/heads/main HEAD", REWRITE)

    def test_state_cherry_pick(self):
        self.blocked("git cherry-pick abc123", REWRITE)

    def test_state_revert(self):
        self.blocked("git revert HEAD", REWRITE)

    def test_state_am(self):
        self.blocked("git am x.patch", REWRITE)

    def test_state_filter_branch(self):
        self.blocked("git filter-branch --tree-filter true", REWRITE)

    def test_state_filter_repo(self):
        self.blocked("git filter-repo --path beans", REWRITE)

    def test_state_replace(self):
        self.blocked("git replace abc123 def456", REWRITE)

    def test_state_merge(self):
        self.blocked("git merge other", REWRITE)

    def test_state_pull(self):
        self.blocked("git pull --rebase", REWRITE)

    def test_state_tag(self):
        self.blocked("git tag v1", REWRITE)

    def test_state_tag_delete(self):
        self.blocked("git tag -d v1", REWRITE)

    def test_state_branch_create(self):
        self.blocked("git branch other", REWRITE)

    def test_state_branch_upstream(self):
        self.blocked("git branch --unset-upstream", REWRITE)

    def test_state_checkout_new_branch(self):
        self.blocked("git checkout -b other", REWRITE)

    def test_state_switch_new_branch(self):
        self.blocked("git switch -c other", REWRITE)

    def test_state_stash(self):
        self.blocked("git stash", REWRITE)

    def test_state_stash_pop(self):
        self.blocked("git stash pop", REWRITE)

    def test_state_rewrite_with_git_dir(self):
        self.blocked("git --git-dir=.git reset --hard HEAD", "can't place")

    def test_state_fast_import(self):
        self.blocked("git fast-import", REWRITE)

    def test_state_subtree(self):
        self.blocked("git subtree add --prefix=.claude/skills ../code main", REWRITE)

    def test_state_fetch_into_a_branch(self):
        self.blocked("git fetch . +HEAD~1:refs/heads/main", REWRITE)

    def test_state_pull_into_a_branch(self):
        self.blocked("git pull --ff-only . HEAD~1:refs/heads/main", REWRITE)

    def test_state_worktree_add(self):
        self.blocked("git worktree add ../x", REWRITE)

    def test_state_notes_add(self):
        self.blocked("git notes add -m x HEAD", REWRITE)

    def test_state_symbolic_ref(self):
        self.blocked("git symbolic-ref HEAD refs/heads/other", REWRITE)

    def test_state_reflog_expire(self):
        self.blocked("git reflog expire --expire=now --all", REWRITE)

    def test_state_unlisted_commands(self):
        # a list of reads fails closed on a command nobody listed, builtin or not
        for cmd in ("git gc", "git absorb"):
            with self.subTest(cmd=cmd):
                self.blocked(cmd, REWRITE)

    def test_state_reads(self):
        for cmd in ("git status", "git log --oneline", "git diff", "git tag", "git tag -l 'v*'", "git branch",
                    "git branch --show-current", "git stash list", "git restore --staged beans/a.json",
                    "git checkout -- beans/a.json", "git add beans/a.json", "git rm beans/a.json",
                    "git mv beans/a.json beans/c.json", "git show HEAD", "git rev-parse HEAD", "git fetch",
                    "git fetch origin main", "git ls-remote origin", "git config --get user.name", "git reflog",
                    "git notes list", "git worktree list", "git clone ../code /tmp/x", "git init /tmp/y"):
            with self.subTest(cmd=cmd):
                self.allowed(cmd)

    def test_state_fast_forwards(self):
        self.allowed("git pull --ff-only && git merge --ff-only origin/main")

    def test_code_repo_history_stays_as_it_was(self):
        self.allowed("git reset --hard HEAD && git checkout -b x && git stash && git pull --ff-only", cwd=self.code)

    # the config: broken or unsafe means no agent commits

    def test_config_malformed(self):
        self.config("{")
        self.blocked("git commit -m x -- beans/a.json", BROKEN)

    def test_config_malformed_blocks_state_rewrites(self):
        self.config("{")
        self.blocked("git reset --hard HEAD", BROKEN)

    def test_config_without_state_repos(self):
        self.config({})
        self.blocked("git commit -m x -- beans/a.json", BROKEN)

    def test_config_relative_repo_path(self):
        self.config({"state_repos": [{"path": "src/state", "agent_paths": AGENT_PATHS}]})
        self.blocked("git commit -m x -- beans/a.json", BROKEN)

    def test_config_agent_path_dot_claude(self):
        self.agent_paths("beans/", ".claude/")
        self.blocked("git commit -m x -- beans/a.json", BROKEN)

    def test_config_agent_path_skills(self):
        self.agent_paths("beans/", "skills/")
        self.blocked("git commit -m x -- beans/a.json", BROKEN)

    def test_config_agent_path_hooks(self):
        self.agent_paths("beans/", "hooks")
        self.blocked("git commit -m x -- beans/a.json", BROKEN)

    def test_config_agent_path_settings(self):
        self.agent_paths("beans/", "settings.json")
        self.blocked("git commit -m x -- beans/a.json", BROKEN)

    def test_config_agent_path_repo_root(self):
        self.agent_paths(".")
        self.blocked("git commit -m x -- beans/a.json", BROKEN)

    def test_config_agent_path_absolute(self):
        self.agent_paths("beans/", "/no/such/dir")
        self.blocked("git commit -m x -- beans/a.json", BROKEN)

    def test_config_agent_path_climbing_out(self):
        self.agent_paths("beans/", "../code")
        self.blocked("git commit -m x -- beans/a.json", BROKEN)

    def test_config_agent_path_holding_hooks(self):
        os.makedirs(os.path.join(self.state, "memory", "x", "hooks"))
        self.addCleanup(shutil.rmtree, os.path.join(self.state, "memory", "x"))
        self.blocked("git commit -m x -- beans/a.json", "holds hooks")

    def test_config_nested_repo_files_arent_config(self):
        # a repo cloned under an agent path brings its own AGENTS.md, which this repo can't commit
        path = os.path.join(self.nested, "AGENTS.md")
        open(path, "w").close()
        self.addCleanup(os.remove, path)
        self.allowed("git commit -m x -- beans/a.json")

    # the private forge: an agent's own clones, where every remote is the forge

    def forge_config(self, url=FORGE, **changes):
        """claude-guard.json, and the gitconfig on the machine that it names."""
        self.config({"state_repos": [{"path": "~/src/state", "agent_paths": AGENT_PATHS}],
                     "forge": {"dir": "~/src/forge", "config": "~/forge.gitconfig", "hooks": "~/hooks", "email": AGENT, **changes}})
        with open(self.forge_gitconfig, "w") as f:
            f.write(f"[user]\n\tname = agent\n\temail = {AGENT}\n[core]\n\thooksPath = ~/hooks\n[forge]\n\turl = {url}\n")

    def forge(self, name, **remotes):
        """a clone under the forge dir with these remotes, and a commit by the agent."""
        self.forge_config()
        repo = os.path.join(self.home, "src", "forge", name)
        os.makedirs(repo)
        self.addCleanup(shutil.rmtree, repo)
        self.git(repo, "init", "-q")
        self.git(repo, "config", "include.path", "~/forge.gitconfig")
        self.git(repo, "commit", "-q", "--allow-empty", "-m", "x")
        for remote, url in remotes.items():
            self.git(repo, "remote", "add", remote, url)
        return repo

    def test_forge_work(self):
        repo = self.forge("ok", origin=FORGE + "me/ok.git")
        for cmd in ("git add . && git commit -m x", "git commit --amend -m no-verify", "git commit -am '- now'", "git rebase main",
                    "git rebase --continue", "git push", "git push -u origin x", "git push --force-with-lease origin HEAD:x",
                    "git fetch -q origin && git rebase origin/main && git push -f", "git push 2>&1 | tail -3"):
            with self.subTest(cmd=cmd):
                self.allowed(cmd, cwd=repo)

    def test_forge_work_from_another_dir(self):
        repo = self.forge("far", origin=FORGE + "me/x.git")
        for cmd in (f"cd {repo} && git commit -m x && git push", f"git -C {repo} push", f"cd {repo} && \\\n  git add -A &&\n  git push",
                    "cd ~/src/forge/far && git push"):
            with self.subTest(cmd=cmd):
                self.allowed(cmd, cwd=self.state)

    def test_forge_message_can_say_anything(self):
        repo = self.forge("said", origin=FORGE + "me/x.git")
        for msg in ("'costs $5; `git push origin :x`'", "'why\n\ngit push origin main\n'", "--no-verify", '"{a,b} HOME= .git/config | && #"'):
            with self.subTest(msg=msg):
                self.allowed(f"git commit -m {msg}", cwd=repo)

    def test_forge_takes_only_a_plain_line(self):
        # each of these could run a push or a commit somewhere the guard didn't look
        repo = self.forge("plain", origin=FORGE + "me/x.git")
        for cmd in ("git push; true", "(git push)", "{ git push; }", "for r in a b; do git push; done", "if true; then git push; fi",
                    "git push &", "git push || true", "git push\ngit status", "git push origin $B", "git push origin {:x,:y}",
                    "git push origin ?x", 'git push origin "$(echo :x)"', "git push origin `echo :x`", "git push origin \\:x", "git push # x",
                    "git push > ../x", "cd .. | true && git push", 'git commit -m "$X"', "git commit -m 'x", "git push | tee x"):
            with self.subTest(cmd=cmd):
                self.assertEqual(self.guard(cmd, cwd=repo).returncode, 2)

    def test_forge_line_holds_only_cd_and_git(self):
        repo = self.forge("only", origin=FORGE + "me/x.git")
        for cmd in ("npm install && git commit -am x", "cat x >> .git/config && git push", "HOME=/tmp/h git push", "A+=x git push",
                    "env -u HOME git commit -m x", "unset HOME && git push", "export HOME=/tmp/h && git commit -m x", "eval 'git push'",
                    "bash -c 'git push'", "echo :x | xargs git push origin", "git config core.hooksPath x && git commit -m x",
                    "git remote -v set-url origin x && git push", "git checkout x && git commit --amend --no-edit", "git lfs push origin",
                    "git merge other", "git cherry-pick x", "git am x", "git commit-tree x", "git fast-import", "git filter-branch"):
            with self.subTest(cmd=cmd):
                self.assertEqual(self.guard(cmd, cwd=repo).returncode, 2)

    def test_forge_line_takes_known_flags(self):
        repo = self.forge("flags", origin=FORGE + "me/x.git")
        for cmd in ("git commit -n -m x", "git commit --no-veri -m x", "git commit -m -- --no-verify", "git commit --author='x <x@x>' -m x",
                    "git commit -C HEAD", "git commit -Sx -m x", "git commit --g=x -m x", "git rebase -x ls main", "git rebase -m -x ls main",
                    "git rebase -mx ls main", "git rebase -i main", "git rebase --no-verify main", "git push -d origin x", "git push --mirror",
                    "git push --prune origin x", "git push --no-verify", "git push --repo=x", "git add . && git log --output=x && git push"):
            with self.subTest(cmd=cmd):
                self.blocked(cmd, "isn't a flag the guard knows", cwd=repo)
        for cmd in ("git -c user.name=x commit -m x", "git --git-dir=x push", "git --bare push"):
            with self.subTest(cmd=cmd):
                self.blocked(cmd, "go on a line", cwd=repo)

    def test_forge_dir_is_spelled_out(self):
        repo = self.forge("dir", origin=FORGE + "me/x.git")
        os.symlink(self.code, os.path.join(repo, "link"))
        for cmd in (f"git -C {repo}/link/.. push", "cd sub && git push", f"cd '{repo}' && git push", "cd - && git push", "cd && git push"):
            with self.subTest(cmd=cmd):
                self.blocked(cmd, "one absolute path", cwd=repo)
        for cmd in (f"cd {repo}/link && git push", f"cd {self.code} && git push", f"git -C {self.code} push", f"cd {repo} && git -C {self.code} push"):
            with self.subTest(cmd=cmd):
                self.blocked(cmd, "isn't in a clone", cwd=repo)

    def test_forge_push_goes_to_a_remote(self):
        repo = self.forge("to", origin=FORGE + "me/x.git")
        for cmd in ("git push git@github.com:me/x.git main", "git push https://github.com/me/x", f"git push {self.code} main", "git fetch ext::x && git push"):
            with self.subTest(cmd=cmd):
                self.blocked(cmd, "name one of the clone's remotes", cwd=repo)

    def test_forge_branch_delete(self):
        repo = self.forge("delete", origin=FORGE + "me/x.git")
        for cmd in ("git push origin :x", "git push origin +:x", "git push origin main ':x'", "git push origin -- :x"):
            with self.subTest(cmd=cmd):
                self.blocked(cmd, "deleting a branch", cwd=repo)
        self.blocked("git branch -D x", "deleting a branch", cwd=repo)

    def test_forge_clone_with_any_other_remote(self):
        for i, url in enumerate(("git@github.com:me/x.git", "https://forge.invalid.example.com/x", "https://forge.invalid:8443/x", FORGE + "../x")):
            with self.subTest(url=url):
                repo = self.forge(f"mixed{i}", origin=FORGE + "me/x.git", other=url)
                for cmd in ("git push", "git push origin main", "git commit -m x", "git rebase main"):
                    self.blocked(cmd, "every remote has to be on", cwd=repo)

    def test_forge_dir_with_no_remote(self):
        self.blocked("git commit -m x", "every remote has to be on", cwd=self.forge("bare"))

    def test_forge_remote_outside_the_forge_dir(self):
        self.forge_config()
        self.git(self.code, "remote", "add", "origin", FORGE + "me/x.git")
        self.addCleanup(self.git, self.code, "remote", "remove", "origin")
        self.blocked("git push", PUSHES, cwd=self.code)
        self.blocked("git commit -m x", OUTSIDE, cwd=self.code)

    def test_forge_clone_sets_only_plain_keys(self):
        for i, (key, value) in enumerate((("remote.origin.pushurl", FORGE + "me/y.git"), ("url.x:.pushInsteadOf", FORGE), ("remote.pushDefault", "origin"),
                                          ("branch.main.pushRemote", "origin"), ("remote.origin.mirror", "true"), ("remote.origin.push", ":x"),
                                          ("remote.origin.proxy", "http://x"), ("remote.origin.vcs", "x"), (f"http.{FORGE}.proxy", "http://x"),
                                          ("push.recurseSubmodules", "on-demand"), ("submodule.recurse", "true"), ("core.hooksPath", "/dev/null"),
                                          ("core.worktree", "/tmp"), ("user.email", AGENT), ("include.path", "x"), ("core.fsmonitor", "x"))):
            with self.subTest(key=key):
                repo = self.forge(f"keys{i}", origin=FORGE + "me/x.git")
                self.git(repo, "config", key, value)
                for cmd in ("git push", "git commit -m x"):
                    self.assertEqual(self.guard(cmd, cwd=repo).returncode, 2, cmd)

    def test_forge_clone_loads_the_one_config(self):
        repo = self.forge("loads", origin=FORGE + "me/x.git")
        self.git(repo, "config", "--add", "include.path", "~/other.gitconfig")
        self.blocked("git push", "and nothing else", cwd=repo)
        self.git(repo, "config", "--unset-all", "include.path")
        self.blocked("git commit -m x", "has to include", cwd=repo)

    def test_forge_with_no_config_on_the_machine(self):
        repo = self.forge("none", origin=FORGE + "me/x.git")
        os.remove(self.forge_gitconfig)
        for cmd in ("git push", "git commit -m x"):
            with self.subTest(cmd=cmd):
                self.blocked(cmd, "has to set forge.url", cwd=repo)

    def test_forge_branch_set_to_another_place(self):
        repo = self.forge("branch", origin=FORGE + "me/x.git")
        self.git(repo, "config", "branch.main.remote", "origin")
        self.allowed("git push", cwd=repo)
        self.git(repo, "config", "branch.main.remote", "git@github.com:me/x.git")
        self.blocked("git push", "isn't one of its remotes", cwd=repo)

    def test_forge_rewrite_in_the_global_config(self):
        repo = self.forge("rewrite", origin=FORGE + "me/x.git")
        self.git(self.home, "config", "--global", "url.git@github.com:.pushInsteadOf", FORGE)
        self.addCleanup(self.git, self.home, "config", "--global", "--unset", "url.git@github.com:.pushInsteadOf")
        self.blocked("git push", "every remote has to be on", cwd=repo)

    def test_forge_commit_with_no_scan(self):
        # the hook can be gone, or the global config can point somewhere else
        repo = self.forge("scan", origin=FORGE + "me/x.git")
        for hooks in ("~/other", "~/src"):
            with self.subTest(hooks=hooks):
                self.forge_config(hooks=hooks)
                self.blocked("git commit -m x", "nothing scans the commit", cwd=repo)
        self.forge_config()
        for hook in ("pre-commit", "pre-push"):
            path = os.path.join(self.home, "hooks", hook)
            os.chmod(path, 0o644)
            with self.subTest(hook=hook):
                self.blocked("git commit -m x", "nothing scans the commit", cwd=repo)
            os.chmod(path, 0o755)

    def test_forge_commit_under_another_name(self):
        repo = self.forge("name", origin=FORGE + "me/x.git")
        self.git(self.home, "config", "--global", "author.email", "owner@x.invalid")
        self.addCleanup(self.git, self.home, "config", "--global", "--unset", "author.email")
        self.blocked("git commit -m x", f"wouldn't be by {AGENT}", cwd=repo)

    def test_forge_env_the_session_inherited(self):
        repo = self.forge("env", origin=FORGE + "me/x.git")
        for env in ({"GIT_DIR": ".git"}, {"GIT_CONFIG_COUNT": "0"}):
            with self.subTest(env=env):
                self.blocked("git push", "sets git env", cwd=repo, env=env)

    def test_forge_amend(self):
        repo = self.forge("amend", origin=FORGE + "me/x.git")
        self.allowed("git commit --amend --no-edit", cwd=repo)
        self.blocked("git rebase main && git commit --amend --no-edit", "only the agent's own commit", cwd=repo)
        self.git(repo, "commit", "-q", "--allow-empty", "-m", "x", "--author=owner <owner@x.invalid>")
        self.blocked("git commit --amend --no-edit", "only the agent's own commit", cwd=repo)

    def test_forge_refusal_says_if_a_retry_helps(self):
        repo = self.forge("retry", origin=FORGE + "me/x.git")
        self.blocked("git push; true", "fix it and retry", cwd=repo)
        self.blocked("git push; true", "don't retry it another way", cwd=self.code)

    def test_forge_config_broken(self):
        repo = self.forge("broken", origin=FORGE + "me/x.git")
        for changes in ({"dir": "src/forge"}, {"dir": None}, {"url": "https://forge.invalid"}, {"url": "git@github.com:"}, {"config": "x"}, {"config": None},
                        {"hooks": "hooks"}, {"email": None}):
            with self.subTest(changes=changes):
                self.forge_config(**changes)
                self.blocked("git push", "the forge check failed too", cwd=repo)
        for forge in (None, "x"):
            with self.subTest(forge=forge):
                self.config({"state_repos": [], "forge": forge})
                self.assertEqual(self.guard("git push", cwd=repo).returncode, 2)

    # a push outside the forge, in words the parser reads wrong

    def test_push_the_parser_misses(self):
        self.forge_config()
        for cmd in ("git fetch && \\\ngit push origin main", "true;>log git push origin main", "A+=x git push origin main", "{ git push; }",
                    "if true; then git push; fi", "for r in a; do git push; done", "! git push", "# it's\ngit push origin main\n# it's",
                    "echo '<<EOF'\ngit push\nEOF", "{ git -C . --no-pager \\\n push; }", "{ git -c a=b push; }"):
            with self.subTest(cmd=cmd):
                self.blocked(cmd, PUSHES, cwd=self.code)

    def test_push_as_a_plain_word(self):
        for cmd in ("git stash push", "git log --grep push", "grep -rn 'git push' .", "git commit -m 'no git push here' -- beans/a.json"):
            with self.subTest(cmd=cmd):
                self.allowed(cmd, cwd=self.code if "commit" not in cmd else self.state)

    # the checkout the guard runs from, which the live hooks, settings and rules link into

    def live(self):
        live = os.path.join(self.home, "src", "live")
        os.makedirs(live)
        self.addCleanup(shutil.rmtree, live)
        self.git(live, "init", "-q")
        shutil.copy(GUARD, live)
        link = os.path.join(self.home, ".claude", "hooks", "claude-guard")
        os.symlink(os.path.join(live, "claude-guard"), link)
        self.addCleanup(os.remove, link)
        self.path = link
        return live

    def test_live_checkout(self):
        live = self.live()
        for cmd in (f"git pull --ff-only {FORGE}me/x.git x", "git checkout FETCH_HEAD -- src", "git merge --ff-only x",
                    "git restore --source=x .", "git switch x", "git stash pop", "git apply --stat --apply x.patch", "git bisect reset x"):
            with self.subTest(cmd=cmd):
                self.blocked(cmd, "which the live hooks", cwd=live)
        for cmd in (f"cd {live} && git checkout x", f"git -C {live} checkout x", f"git --git-dir={live}/.git --work-tree={live} checkout x",
                    f"git --git-dir={live}/.git --work-tree={live} checkout -b x"):
            with self.subTest(cmd=cmd):
                self.blocked(cmd, "which the live hooks", cwd=self.code)
        self.blocked(f"GIT_DIR={live}/.git GIT_WORK_TREE={live} git checkout x", "git env", cwd=self.code)

    def test_live_checkout_still_takes_other_work(self):
        live = self.live()
        for cmd in ("git status", "git fetch", "git diff", "git stash list", "git add .", f"cd {self.code}\ngit checkout x", "git clone x y && cd y && git checkout x"):
            with self.subTest(cmd=cmd):
                self.allowed(cmd, cwd=live)
        self.allowed("source .venv/bin/activate && git checkout x", cwd=self.code)


class Wired(unittest.TestCase):
    """how guardrails/settings.json runs the guard, and the denies behind it."""

    def setUp(self):
        with open(os.path.join(ROOT, "guardrails", "settings.json")) as f:
            self.settings = json.load(f)
        self.deny = self.settings["permissions"]["deny"]

    def run_hook(self, body, path="/usr/bin:/bin"):
        """what claude code gets from the hook, with this text as the guard, or none."""
        hook = self.settings["hooks"]["PreToolUse"][0]["hooks"][0]["command"]
        with tempfile.TemporaryDirectory() as home:
            if body:
                guard = os.path.join(home, ".claude", "hooks", "claude-guard")
                os.makedirs(os.path.dirname(guard))
                with open(guard, "w") as f:
                    f.write(body)
                os.chmod(guard, 0o755)
            data = json.dumps({"tool_input": {"command": "git reset --hard x"}, "cwd": home})
            return subprocess.run(["sh", "-c", hook], input=data, env={"HOME": home, "PATH": path}, capture_output=True, text=True).returncode

    def test_a_guard_that_cant_run_blocks(self):
        # claude code only stops on exit 2. a missing file gives 127, a crash gives 1
        for body, code in ((None, 2), ("#!/bin/sh\nexit 1\n", 2), ("#!/bin/sh\nexit 2\n", 2), ("#!/bin/sh\nexit 0\n", 0)):
            with self.subTest(body=body):
                self.assertEqual(self.run_hook(body), code)

    def test_a_guard_that_takes_too_long_blocks(self):
        with open(GUARD) as f:
            body = f.read()
        seconds = int(re.search(r"signal\.alarm\((\d+)\)", body)[1])
        self.assertLess(seconds, self.settings["hooks"]["PreToolUse"][0]["hooks"][0]["timeout"])
        stuck = body.replace(f"signal.alarm({seconds})", "signal.alarm(1)\n    import time; time.sleep(3); return 0")
        self.assertEqual(self.run_hook(stuck), 2)

    def test_every_name_for_github_is_denied(self):
        with open(os.path.join(ROOT, "src", "ssh", ".ssh", "config")) as f:
            blocks = re.split(r"^Host\s+", f.read(), flags=re.M)[1:]
        names = {h for b in blocks if re.search(r"^\s*HostName\s+github\.com\s*$", b, re.M | re.I) for h in b.splitlines()[0].split()}
        self.assertTrue(names)
        for name in {"github", "git@", *names}:
            with self.subTest(name=name):
                self.assertIn(f"Bash(git push *{name}*)", self.deny)

    def test_the_live_git_config_and_hooks_are_denied(self):
        # a forge commit isn't signed, so these files are all that scan and name it
        for path in ("~/src/iamnande/dotfiles/src/git/**", "~/.claude/hooks/**", "~/.config/forgejo/**"):
            with self.subTest(path=path):
                self.assertIn(f"Edit({path})", self.deny)

    def test_where_the_forge_is_stays_out_of_this_repo(self):
        with open(GUARD + ".json") as f:
            for text in (f.read(), json.dumps(self.settings)):
                self.assertNotRegex(text, r"https?://")


if __name__ == "__main__":
    unittest.main()
