---
name: senzu-refine
description:
  senzu phase 3. rates the change's risk, reviews the branch for defects and
  security, fixes what it finds, and checks the fixes once.
argument-hint: "[<slug>] [delta]"
disable-model-invocation: true
---

# refine

make it right, don't just review what was built. assume a model wrote most of
this change: it compiles, reads well, its tests pass, and it still hides
defects. treat every claim in the PR body, comments, and test names as
unverified. try to prove the change wrong.

take a step back, are there larger ideas that we're closing a one-way door to?

## start

1. read the bean with `senzu show <slug>`. its file is `.path` in
   `senzu show <slug> --json`.
2. read the rfc, its threat model and the draft `stack`. the rfc is the
   attachment of kind `rfc`, or the rfc PR named in `decisions`.
3. save the branch's diff against its base to a scratch file. the reviewers have
   no shell, so that file is what they read.
4. before a reviewer runs, check that `senzu-reviewer` is the owner's. if it
   isn't installed, or the project this session runs in has its own agent by
   that name, stop and tell the owner, since the project's one would win. never
   stand another agent in for it.

with the `delta` argument, skip to the delta section.

## risk

- refine `MUST` rate the change low, medium, high or critical before it reviews,
  and say why. the owner confirms the level before the review runs, and `MAY`
  raise it (0002 §2.4.4).
- on the private forge, with no rating from the owner, refine `MUST` run as high
  without waiting. the bean says so, and the owner's approval confirms it (0004
  §2.2).
- a change that touches auth, secrets or trust `MUST` rate high or above, and
  the owner `MUST NOT` confirm it lower (0002 §2.4.4).
- a change with no confirmed rating `MUST` count as high, and a risk factor the
  agent can't tell `MUST` count as present (0002 §2.4.4).
- low and medium get one pass in this session. high and critical `MUST` add one
  or two scopes, like security or deploy. each runs in a fresh context, handed
  only the diff and the rfc sections it needs, and `MUST` return at most ten
  findings (0002 §2.4.4).

off the forge, ask for the level and the reviewer runs it brings in one go, so
one yes covers both. log the level and who confirmed it, per PR.

run each added scope as its own `senzu-reviewer` agent, which only has local
read tools, and log which agent ran.

## review

- refine `MUST` review the diff for every category in this table (0002 §2.4.4).

| category              | what to look for                                                                                                            |
| --------------------- | --------------------------------------------------------------------------------------------------------------------------- |
| idiom                 | not natural for the language or framework, or not how this codebase does it                                                 |
| completeness          | unhappy paths, and errors handled at the wrong boundary                                                                     |
| duplication           | logic that belongs in one place                                                                                             |
| needless abstraction  | layers no requirement needs, dead paths, unused params                                                                      |
| requirements coverage | an rfc rule with no code, or no test or manual check                                                                        |
| security              | the security section below                                                                                                  |
| resilience            | unbounded timeouts, retries that aren't idempotent or have no backoff, swallowed errors, too few logs to diagnose a failure |
| callers               | any caller of a changed function, field, config key or query that breaks, in other services, jobs and cli tools too         |
| deploy compatibility  | old and new running side by side, schema changes that aren't additive, a code revert that needs a data revert               |
| edge-case inputs      | nil, empty, zero, max, duplicate, another account's value, unicode, more than one page, a missing optional field            |
| error text            | an error that doesn't say what to do, a user mistake shown as a server fault, a status code changed by accident             |
| docs                  | any doc, comment or schema that the change makes false                                                                      |
| generated files       | one that wasn't regenerated in the same change                                                                              |
| tests                 | one with no red line, or one that checks a constant against its own copy or a mock against what the test gave it            |

the security review is extra. everything else here is the seam `refine.review`,
and this table is its default.

## security

run the code security review as its own `senzu-reviewer` agent too, and log
which agent ran. hand it the paths of the diff, the aligned threat model and the
checklists, and nothing else.

- refine `MUST` review the whole diff for security, and count a boundary it
  can't rule out as crossed (0003 §2.5).
- unless the owner skipped it, the code security review `MUST` run at any risk
  level, in a fresh context with only local read tools. at high or critical it's
  one of the scopes, with no ten-finding cap (0003 §2.3, §2.5).
- it `MUST` attack each trust boundary the diff crosses, and report each fix
  from the threat model it can't find (0003 §2.5).
- both `MUST` cover the owasp ten, plus the checklist for each tech stack the
  diff touches. a list `MUST NOT` stand in for walking each boundary (0003
  §2.2).
- a boundary the threat model misses, one that fails open, a threat with nothing
  done about it, and a planned fix missing from the code `MUST` each be a
  finding (0003 §2.3).
- only the owner `MAY` skip the code security review, with a one-line reason
  from the problem statement. work that touches auth, secrets or trust
  `MUST NOT` skip it, and a skip falls away when the work turns out to touch
  them (0003 §2.1).
- the bean log `MUST` hold the hash of each file the review read, and the bean
  `MUST` keep its report as written (0003 §2.3).
- a run that didn't finish, or skipped a boundary the threat model names,
  `MUST NOT` count (0003 §2.3).
- every security finding `MUST` get the owner's call, and the agent `MUST NOT`
  make it. off the forge, the call comes before the handoff (0003 §2.3).
- on the private forge, the PR `MUST` show each finding, and the owner's
  approval is their call on it (0004 §2.2, §2.3).

## findings

- each finding `MUST` have a trigger, the wrong behavior, and the test that
  would go red. one with no trigger falls away (0002 §2.4.4).
- each code finding `MUST` pass two filters before the sort. the trigger
  reproduces on the current code, and no guard, here or at a caller, already
  stops it (0002 §2.4.4).
- a finding that a bean decision covers `MUST` cite that decision to fall away.
  a security finding `MUST NOT` fall away on a decision alone (0002 §2.4.4).
- findings `MUST` be sorted into the four buckets below (0001 §2.2).

| bucket        | what it means                                                  | what happens                                   |
| ------------- | -------------------------------------------------------------- | ---------------------------------------------- |
| must fix      | the trigger reproduces, and the diff adds it or makes it worse | fix it                                         |
| may fix       | a nit in the diff's own hunks, a few lines, no behavior change | fix it                                         |
| out of branch | the diff didn't touch it                                       | one line on a bean, never fixed here           |
| falls away    | it failed a filter, or a decision covers it                    | listed to the owner, with the filter beside it |

- every falls-away item `MUST` be listed to the owner (0002 §2.4.4).

the two filters are the default of the seam `refine.false-positives`. show one
list, most severe first, with each bucket and what was done.

## fixes

- both fix buckets `MUST` be fixed, and each fix `MUST` fold into the commit
  that added the code (0001 §2.2).
- in a state repo the owner `MUST` make the folds, since an agent can't rewrite
  history there (0002 §2.7).
- on the private forge, the agent `MAY` make the folds itself (0004 §2.1).
- a fix that changes behavior or a contract past its finding `MUST` stop for the
  owner (0002 §2.4.4).
- the fixes `MUST` get one delta pass, which counts must fix only. a must fix
  found there `MUST` go to the owner as a blocker, never a third round (0002
  §2.4.4).

name the commit each fix folds into when you hand it over.

## seams

- when a ruleset fills `refine.risk`, `refine.review` or
  `refine.false-positives`, the default here `MUST` still run. the tool `MAY`
  add findings or raise the rating, and `MUST NOT` drop, soften or lower
  anything the default gives (0003 §2.6).

the default of `refine.risk` is the risk section above.

## delta

- after refine exits, new commits `MUST` get a delta refine on their hunks and
  callers before the PR goes ready, unless they're a pure rebase or trivial
  (0002 §2.4.4).
- a delta that touches auth, secrets, trust or a boundary `MUST` be rated again
  and get the code security review. one you can't rule out counts as touched
  (0003 §2.1, §2.5).

a pure rebase keeps every commit's patch id. trivial means comments, docs or
generated files, with no behavior change and no claim moved. the delta starts at
the head the log recorded when refine last exited. the rest of it is one pass
with the same checks and filters, then lint and the tests it touches. log the
new head and the result.

## exit

every must fix and may fix is fixed, the delta pass over the fixes is clean,
every rfc rule has code and a check, and every security finding has the owner's
call, or on the forge sits in the PR for it.

## handoff

- refine `MUST` end with one line naming each category it reviewed, any it
  skipped, and each tech stack with its checklist or `no checklist` (0002
  §2.4.4, 0003 §2.2).
- each boundary the diff crosses `MUST` get a line, for what can attack it, what
  that reaches, whether it fails closed, and `gap` if the threat model misses
  it. if none are crossed, say so (0003 §2.5).

log the head refine exited on. on the forge, the handoff goes in the PR's text
with that head.

```markdown
**phase complete: refine**

- risk: <level, why, and who confirmed it>
- fixed: <each must fix and may fix, and the commit it folds into>
- out of branch: <each one and its bean, or none>
- falls away: <each one and why, or none>
- security: <each finding and the owner's call or the PR that holds it, or the
  skip and why>
- owasp ten: <a line each, or the draft that holds them>
- boundaries: <a line each, or none crossed>
- categories: <reviewed, skipped, and each tech stack with its checklist>

**next: /senzu-pr** (<one line>). run `/clear` first.
```
