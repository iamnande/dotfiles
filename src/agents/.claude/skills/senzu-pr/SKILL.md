---
name: senzu-pr
description:
  senzu phase 4. hands over a facts outline and a submission preview for each
  PR, answers review threads and failing ci, and gets each PR ready to merge.
  the owner opens it and posts.
argument-hint: "[<slug>]"
disable-model-invocation: true
---

# pr

get each PR in front of a reviewer, and then through review.

## start

1. read the bean with `senzu show <slug>`. its file is `.path` in
   `senzu show <slug> --json`.
2. pick up each PR in `prs` where its last log entry left it. the draft `stack`
   gives the order and each PR's base. a PR that builds on another has that
   one's branch as its base.

## outline

- pr `MUST NOT` start the outline until lint, the tests and `senzu check` pass
  on the branch tip, and refine or its delta has passed (0002 §2.4.5).
- the agent `MUST` hand over a facts outline with no prose: what changed, why,
  the tests and their red lines, and links. the owner writes the title and body
  (0002 §2.4.5).
- a PR `MUST NOT` close its issue. the outline gives the issue id with no
  closing keyword, and rollout closes it (0002 §2.4.5).

the outline is the seam `pr.compose`, and the rule above is its default. suggest
a screenshot where one helps, like terminal output or a ui change.

- a tool that fills the seam runs in place of the default, and `MUST` still give
  the facts the outline needs (0002 §2.3, 0003 §2.6).

## preview

- each PR `MUST` get a submission preview before it's opened, and the owner
  opens it (0001 §2.2).

```markdown
**<repo>: <branch> into <base>**

- opens as: draft
- title: <the owner's>
- body: <path to the owner's body file>
- issue: <id, with no closing keyword, or none>
- gate: <lint, tests, senzu check and refine, with results>
```

hand over the push command, then how to open it. that's the forge's cli where
the owner is logged in, with the body passed as a file, else the link to the
forge's new PR page. don't wrap lines in the body, since a forge shows each
newline as a break. once it's up, add its url to `prs`.

## review

- the agent `MUST NOT` poll review or ci status. it checks when the owner asks,
  then reports what's pending (0002 §2.4.5).
- each review thread or failing ci job `MUST` get a fix, as one diff the owner
  commits, or a drafted reply that says why not (0002 §2.4.5).
- replies `MUST` go to the owner together, and post only on their word (0002
  §2.4.5).
- real bugs found in review `MUST` go in the outline, with no review narrative
  (0002 §2.4.5).

with no forge login on this machine, read a public repo's PRs, comments and ci
through the forge's api without one, and hand the replies over for the owner to
post. that view can't tell which threads are resolved, and it can't see a
private repo, so ask the owner for those.

## ready

- commits added since refine exited `MUST` get a delta refine before the PR goes
  ready, unless they're a pure rebase or trivial (0002 §2.4.4).

when every thread has its fix or reply and ci is green, hand over any change the
body needs. the owner marks the PR ready.

## exit

every PR in the stack is ready for review, with no thread left open and ci
green.

## handoff

```markdown
**phase complete: pr**

- prs: <each url, its base, and its state>
- threads: <how many were fixed, how many got a reply>
- found in review: <each real bug, or none>
- delta refine: <the result, or not needed and why>

**next: /senzu-rollout** (<one line>). run `/clear` first.
```
