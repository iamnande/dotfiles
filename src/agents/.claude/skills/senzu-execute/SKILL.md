---
name: senzu-execute
description:
  senzu phase 2. implements the rfc's stack one green, commit-sized diff at a
  time. on the private forge the agent commits each one, elsewhere the owner
  does.
argument-hint: "[<slug>]"
disable-model-invocation: true
---

# execute

build the stack in small steps, one idea per diff.

## start

1. read the bean with `senzu show <slug>`. its file is `.path` in
   `senzu show <slug> --json`.
2. read the rfc. it's the attachment of kind `rfc`, or the rfc PR named in
   `decisions`.
3. read the draft `stack`, which holds the commit layout and the pr stack. the
   next step is its first commit that hasn't landed.
4. work in the worktrees in `repos`, one branch per PR. a PR that the stack
   bases on another branches from that one. a repo on the private forge is
   worked in the agent's own clone of it.

## steps

- each step `MUST` be the stack's next commit. a step that doesn't fit is a
  stack change, made with the owner (0002 §2.4.3).
- on the private forge, the agent `MUST` commit each green diff in its own
  words, and `MAY` go on to the next step without the owner (0004 §2.1, §2.2).
- the agent `MUST` stop at a decision that's the owner's, a check it can't get
  green, and work that turns out to touch auth, secrets, trust or the public ci.
  it `MUST` stop before it builds a new or changed dependency (0004 §2.2).
- off the forge, the next diff `MUST NOT` start until the owner has committed
  the last (0001 §2.2).
- in a state repo, the agent `MUST` commit the step once, at the green diff, on
  the owner's go (0002 §2.7).

## checks

- before it's handed over, each diff `MUST` pass the repo's lint, the tests and
  evals it touches, and the checks the stack names for its commit (0002 §2.4.3).
- edits `MUST` go through the repo's formatter, where it has one (0002 §2.4.3).
- each new test `MUST` name its red line in the bean's `log`. a test with no red
  line `MUST` be deleted or made to assert something (0002 §2.4.3).
- a test that guards a fix or a contract `MUST` be seen red once. apply the red
  line, watch it fail, and revert it (0002 §2.4.3).

the red line is the one-line change to the code that turns the test red. it goes
in the log with the test's name and the failure it showed, not in the commit.

## handover

each step ends with a handover. off the forge, the step then stops. on the
forge, the handover goes in the bean's log and the agent goes on.

- the handover `MUST` list each command that ran and its result (0002 §2.4.3).

```markdown
**<the step's name>**

- changed: <what and why, and which files>
- ran: <each command, and its result>
- red lines: <each new test and its red line, or none and why>
- next: <the next step in the stack>
```

## commit message

- off the forge, a commit message `MUST` be drafted only when the owner asks for
  one (0002 §2.4.3).

that draft is the seam `execute.commit-message`. the default is
`type(scope): subject`, with `[<ISSUE>]` on the end when the bean has an issue.
on the forge, the agent's own messages follow the same seam.

## exit

every commit in the stack has landed, or left the stack with the owner's ok. all
checks pass, every new test has its red line in the log, and nothing blocks.

## handoff

the log entry holds the steps done, their commits and their red lines.

```markdown
**phase complete: execute**

- built: <what landed, by PR>
- checks: <lint, tests and evals, with results>
- stack changes: <each one, or none>
- left open: <each item, or none>

**next: /senzu-refine** (<one line>). run `/clear` first.
```
