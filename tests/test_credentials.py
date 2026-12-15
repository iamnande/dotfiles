"""tests for the credential list, the files no agent may open (rfc 0004 §2.1).

settings.json can't hold a comment, so the list and its reasons live here, and
guardrails/settings.json has to deny a read of each path on it. a new login, key
or token gets a line in both.

a read deny stops an agent's file tools, and `cat` and friends when claude code
can read the command. a shell can still open these files, and the rfc accepts
that.
"""
import fnmatch
import glob
import json
import os
import re
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
CREDENTIALS = [
    # keys, the agents' own included. the patterns take the .pub files along
    "~/.ssh/id_*",
    "~/.ssh/.*.senzu-agent*",
    "~/.gnupg/**",
    "~/.pki/**",
    "~/.local/share/keyrings/**",
    "~/Downloads/**/*.pem",
    # claude code's own login, and the keys to its running sessions
    "~/.claude/.credentials.json",
    "~/.claude.json",
    "~/.claude/**/*.key",
    # the forge: its secrets, the agent's token and every account's password hash
    "~/.config/forgejo/**",
    "~/.local/share/forgejo/**",
    # bitwarden, the app and the cli
    "~/.config/Bitwarden*/**",
    # a browser's cookies are logins too
    "~/.mozilla/**",
    "~/.config/mozilla/**",
    "~/.config/BraveSoftware/**",
    "~/.config/chromium/**",
    "~/.config/google-chrome*/**",
    "~/.config/microsoft-edge*/**",
    "~/.config/vivaldi*/**",
    # where tools keep a token, whether or not the tool is here yet
    "~/.config/*token*",
    "~/.config/gh/hosts.yml",
    "~/.config/gcloud/**",
    "~/.aws/**",
    "~/.cargo/credentials*",
    "~/.docker/config.json",
    "~/.git-credentials",
    "~/.kube/**",
    "~/.netrc",
    "~/.npmrc",
    "~/**/.env",
]


class Credentials(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(ROOT, "guardrails", "settings.json")) as f:
            deny = json.load(f)["permissions"]["deny"]
        self.denied = [m[1] for m in (re.fullmatch(r"Read\((.*)\)", rule) for rule in deny) if m]

    def test_every_credential_is_denied(self):
        self.assertEqual(sorted(self.denied), sorted(CREDENTIALS))

    def test_every_key_these_dotfiles_use_is_denied(self):
        # a key under a new name would slip past the patterns above
        keys = []
        for path in [*glob.glob(os.path.join(ROOT, "src", "git", ".gitconfig*")), os.path.join(ROOT, "src", "ssh", ".ssh", "config")]:
            with open(path) as f:
                keys += re.findall(r"^\s*(?:signingKey\s*=|IdentityFile)\s*(\S+)", f.read(), re.M | re.I)
        self.assertTrue(keys)
        for key in {k.removesuffix(".pub") for k in keys}:
            with self.subTest(key=key):
                self.assertTrue(any(fnmatch.fnmatchcase(key, p) for p in self.denied))


if __name__ == "__main__":
    unittest.main()
