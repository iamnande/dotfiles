---
name: senzu-rollout
description:
  senzu phase 5. hands over the merges in order, proves the change where it
  runs, then closes out the issue, the worktrees and the bean.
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

- the owner merges, in the stack's order. a merge `MUST` be confirmed from the
  forge's state, never from titles or ticket text (0002 §2.4.6).

before each merge, check that the PR is approved and ci is green. then hand over
the merge the way that repo does it. with no forge login on this machine, a
public repo's merge state reads fine from the forge's api without one. for a
private repo, fetch and look for the commit on the base branch.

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

learnings go in the log. when the rfc sits beside the bean, its close-out section
says what moves into the repo's docs first. remove a worktree with
`git -C <repo> worktree remove <path>`. if git refuses, something in it isn't
committed, so show the owner. then hand over the branch deletes, local and
remote. a squashed or rebased branch needs `-D`, since git can't see that it
merged.

## exit

every PR shows merged, every live check passed where the change runs, the issue
is closed, and the bean is done.

## handoff

```markdown
**phase complete: rollout**

- shipped: <each PR, and where it runs>
- live checks: <each one, and its result>
- learned: <what went well, what didn't, what surprised>
- cleaned up: <worktrees removed, and the branch deletes handed over>
- left over: <each item and its bean, or none>

**next: nothing.** the bean is done.
```
