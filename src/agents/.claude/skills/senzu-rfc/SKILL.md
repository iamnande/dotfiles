---
name: senzu-rfc
description:
  senzu phase 1. creates worktrees, writes the rfc (an rfc PR for lasting rules,
  else beside the bean), gets it an adversarial and a design security review,
  and closes with the commit layout and pr stack.
argument-hint: "[<slug>]"
disable-model-invocation: true
---

# rfc

no lasting code until the rfc is aligned. a quick poc is fine in scratch, with
fake data and no real accounts, tokens or keys, and it's deleted before execute.

## start

1. read the bean with `senzu show <slug>`. its file is `.path` in
   `senzu show <slug> --json`. `decisions`, `open` and `repos` are what the rfc
   builds on.
2. if an rfc may already cover this work, ask the owner. if they confirm it
   does, log the skip with which rfc and why it's current, write the stack, and
   hand off to /senzu-execute.

- the phase `MAY` be skipped only when the owner confirms its output is current,
  and the bean `MUST` log the skip (0001 §2.2).

## worktrees

- rfc `MUST` make one worktree per affected repo before it writes, and work only
  in those from then on (0002 §2.4.2).

`<worktrees>` and `<branch_prefix>` come from `senzu config`, with no prefix
when it's unset. `<name>` is the bean's slug. when the slug is an issue id, add
1-3 words that say what the work is, like `admin-123-short-name`. a second repo
appends `-<repo>` to the dir. fetch first, then:

```sh
git -C <repo> worktree add -b <branch_prefix><name> <worktrees>/<name> origin/<default-branch>
```

a repo on the private forge is worked in the agent's own clone of it instead, on
a branch of its own. that clone counts as the worktree.

record each absolute path and branch in `repos`.

## where it lands

- the rfc `MUST` land as an rfc PR when the work sets lasting rules or changes a
  rule an rfc covers, and `MUST` live in the bean otherwise (0001 §2.2).
- an rfc PR `MUST` start from the owning repo's template, and an rfc beside the
  bean `MUST` start from the base template (0002 §2.4.2).

the owning repo's template is its `rfcs/0000-template.md`, or the one that file
links to. the base template is `templates/rfc.md`, next to this skill, and its
rfc is `<slug>.rfc.md` beside the bean's file. `senzu show` lists it once it
exists. record which one it is in `decisions`. on the private forge, an rfc PR
goes up like any other PR there.

## write

- the specification `MUST` state behaviors and invariants, not a change list
  (0002 §2.4.2).
- each rule `MUST` have a check, which is a test, lint, eval, hook, or by hand.
  it lives where the rule is enforced (0001 §2.2).
- a template section that doesn't apply `MUST` say `N/A` and why (0002 §2.4.2).
- the rfc `MUST` hold a threat model, unless the owner skipped the security
  review. it's each trust boundary, what can go wrong there, and what we do
  about it (0003 §2.4).
- operational considerations `MUST` hold verify (each check, plus the repo's
  lint and tests), live checks (what proves each change where it runs) and
  rollback (how each change comes back out) (0002 §2.4.2).
- what only the owner can settle `MUST` be marked `[qN]`. the owner answers,
  reads the rfc whole, and rewrites what doesn't sound like them (0001 §2.5).

decisions stay in the bean, so the rfc has no section for them.

## reviews

run each review as its own `senzu-reviewer` agent, before the owner aligns the
rfc, and log which agent ran. hand each one the paths of the rfc, the rfcs it
updates or obsoletes, and the bean, and nothing else.

before one runs, check that `senzu-reviewer` is the owner's. if it isn't
installed, or the project this session runs in has its own agent by that name,
stop and tell the owner, since the project's one would win. never stand another
agent in for it.

- each review `MUST` run in a fresh context with only local read tools (0003
  §2.3).
- the rfc `MUST` get an adversarial review in a fresh context (0001 §2.2). it
  hunts for a rule with no check, a check that can't fail or claims a tier it
  doesn't have, a missing failure mode, a gate the work slips past, and a term
  used two ways (0002 §2.4.2).
- the rfc `MUST` get a design security review, as its own run. it attacks each
  trust boundary in the design, for what can attack it, what that reaches, and
  whether it fails closed (0003 §2.4).
- the design security review `MUST` give each of the owasp ten a line, and name
  each tech stack the work touches with its checklist or `no checklist` (0003
  §2.2).
- only the owner `MAY` skip the design security review, with a one-line reason
  from the problem statement. work that touches auth, secrets or trust
  `MUST NOT` skip it, and a skip falls away when the work turns out to touch
  them (0003 §2.1).
- a boundary the threat model misses, one that fails open, and a threat with
  nothing done about it `MUST` each be a finding (0003 §2.3).
- the bean log `MUST` hold the hash of each file a review read, and a line for
  each boundary. each report `MUST` be kept in the bean as written (0003 §2.3,
  §2.4).
- a run that didn't finish, or skipped a boundary the threat model names,
  `MUST NOT` count (0003 §2.3).
- every security finding `MUST` get the owner's call before alignment. the agent
  `MUST NOT` make it (0003 §2.3).
- an edit after the review that changes a boundary or a fix `MUST` get one more
  security run, never a third (0003 §2.4).

the adversarial review is the seam `rfc.review`, and its rule above is the
default.

- when a ruleset fills the seam, the default `MUST` still run. the tool `MAY`
  add findings, and `MUST NOT` drop or soften any (0003 §2.6).

save each report as a draft in the bean. sort the adversarial findings into must
fix and may fix, fix both, and show the owner what changed.

## stack

- the rfc `MUST` close with the commit layout and the pr stack (0001 §2.2).
- the stack `MUST` live in the bean, and its first change PR `MUST` be the steel
  thread, the thinnest end-to-end slice, merged first (0002 §2.4.2).

it's the draft `stack`, and `next.draft` points at it:

```markdown
# stack

## <repo> pr 1: <title>

1. `type(scope): subject`: <what lands>. checks: <which>
2. ...

## <repo> pr 2: <title> (based on pr 1)
```

each execute step is one commit in this list. a step that doesn't fit is a stack
change, made with the owner.

## exit

the owner has aligned the rfc, every rule has a check, both reviews ran or the
bean logs the skip, every security finding has the owner's call, and the stack
is in the bean.

## handoff

```markdown
**phase complete: rfc**

- rfc: <path or PR, and what it decides>
- adversarial review: <what it found and what changed>
- security review: <each finding and the owner's call, or the skip and why>
- stack: <how many PRs, and which is the steel thread>

**next: /senzu-execute** (<one line>). run `/clear` first.
```
