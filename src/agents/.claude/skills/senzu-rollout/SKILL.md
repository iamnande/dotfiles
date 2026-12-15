---
name: senzu-rollout
description:
  senzu phase 5. merges in order, or hands the merges over, takes each approved
  forge change public with one command, proves the change where it runs, then
  closes out the issue, the worktrees and the bean.
argument-hint: "[<slug>]"
disable-model-invocation: true
---

# rollout

ship it, prove it works where it runs, close it out.

## start

1. read the bean with `senzu show <slug>`. its file is `.path` in
   `senzu show <slug> --json`.
2. read the rfc's live checks and rollback. the rfc is the attachment of kind
   `rfc`, or the rfc PR named in `decisions`.
3. read the merge order from the draft `stack`, and each PR's risk level from
   the log.

## merge

- PRs merge in the stack's order. a merge `MUST` be confirmed from the forge's
  state, never from titles or ticket text (0002 §2.4.6).
- on the private forge, the owner's approval on a PR's last commit is the go to
  merge it and to make it public (0004 §2.3).

on the forge, read the PR's reviews before the merge. the approval is the
owner's, on the last commit and not stale, with nothing after it but a rebase
and a comment with its ci results, and no later edit to the PR's text. then the
agent merges it there, fast-forward only.

off the forge, the owner merges. check that the PR is approved and ci is green,
then hand over the merge the way that repo does it. a public repo's merge state
reads fine from the forge's api without a login. for a private repo, fetch and
look for the commit on the base branch.

## going public

- what goes public `MUST` be the approved change and nothing else, as one commit
  of the owner's on top of the public main (0004 §2.4).
- the agent sets it up in a clean worktree, cut from the public main and freshly
  fetched. the owner commits and pushes, with one command the agent hands over
  (0004 §2.4).
- that command `MUST` name the commit the owner approved, not a rebase of it. it
  `MUST` stop before the push unless it pushes one commit on the public main,
  that commit is the approved change, message included, and the secret scan ran
  clean on it (0004 §2.4).

read the public main's commit from the public forge, then check that the
worktree is clean and sits on it. fetch the approved commit into the worktree
from the agent's clone, and check that its parent is that same commit. then hand
over this command, with only the worktree and the two commits filled in:

```sh
cd <worktree> && git merge --squash <approved> && git commit -C <approved> --reset-author && test "$(git rev-parse HEAD~1)" = <public main> && git diff --quiet <approved> HEAD && test "$(git log -1 --format=%B)" = "$(git log -1 --format=%B <approved>)" && test ! -e .gitleaksignore && env -u GITLEAKS_CONFIG GITLEAKS_CONFIG_TOML='extend = { useDefault = true }' gitleaks git --log-opts="-1" --redact --no-banner --ignore-gitleaks-allow . && git push origin HEAD:main
```

the scan runs on gitleaks' own rules, like the forge's pre-commit hook. a repo's
`.gitleaks.toml`, a config in the env or an inline `gitleaks:allow` can't wave a
secret through, and a `.gitleaksignore` stops the command. when the owner's own
checkout of the repo runs live, the command can end by updating it.

`tests/test-publish`, in the repo that holds these skills, runs this command on
scratch repos. the approved change has to go public. a commit underneath, a
stray file, another message, a moved public main, a missing scanner and a seeded
secret each have to stop it (0004 §2.4).

- when the public main moves, the agent `MUST` tell the owner about any commit
  there that isn't an approved change. then it `MUST` move the private main to
  it and rebase the open PRs before another one merges (0004 §2.4).

the owner's commit has the approved commit's tree, so check that, then move the
private main with a lease on the approved commit.

## rollout

- rollout `MUST` verify the change where it runs (0001 §2.2).
- a change rated high or critical that deploys to more than one host or user
  `MUST` roll out in stages, like a flag, a canary, or one host first. each
  stage `MUST` run the rfc's live checks against the deployed change (0002
  §2.4.6).
- a regression `MUST` stop the rollout. the agent surfaces it and proposes the
  rfc's rollback (0002 §2.4.6).
- a rollout that spans days `MUST` checkpoint the bean between stages (0002
  §2.4.6).

a checkpoint is a log entry with the stage, each live check and its result, and
what has to hold before the next stage.

## close-out

- learnings `MUST` be recorded in the bean: what went well, what went wrong or
  slow, and what surprised (0002 §2.4.6).
- the issue `MUST` close only after every PR shows merged (0002 §2.4.6).
- the agent `MAY` remove the worktrees of merged PRs (0002 §2.4.6).
- rollout `MUST` set the bean to done (0002 §2.4.6).

learnings go in the log. when the rfc sits beside the bean, its close-out
section says what moves into the repo's docs first. remove a worktree with
`git -C <repo> worktree remove <path>`. if git refuses, something in it isn't
committed, so show the owner. then hand over the branch deletes, local and
remote. a squashed or rebased branch needs `-D`, since git can't see that it
merged.

## exit

every PR shows merged, every approved forge change is public, every live check
passed where the change runs, the issue is closed, and the bean is done.

## handoff

```markdown
**phase complete: rollout**

- shipped: <each PR, its public commit, and where it runs>
- live checks: <each one, and its result>
- learned: <what went well, what didn't, what surprised>
- cleaned up: <worktrees removed, and the branch deletes handed over>
- left over: <each item and its bean, or none>

**next: nothing.** the bean is done.
```
