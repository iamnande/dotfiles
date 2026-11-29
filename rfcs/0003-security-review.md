# rfc 0003: security review

|           |            |
| --------- | ---------- |
| status    | aligned    |
| updates   | 0002       |
| obsoletes | none       |
| date      | 2026-11-28 |
| author    | @iamnande  |

## abstract

all\* changes get a security review.

security reviews are strictly done in a fresh context, on the design at rfc and
on the code at refine.

refine reviews security from what can attack a change, not from one list.

a tech stack with its own checklist can supplement owasp, but not overrule it -
and regardless of whether a supplemental security checklist exists, the trust
boundary gets a walk.

updates rfc 0002 §2.3, §2.4.2 and §2.4.4.

## terminology

the keywords `MUST`, `MUST NOT`, `SHOULD`, `SHOULD NOT` and `MAY` are to be read
as described in [bcp 14](https://www.rfc-editor.org/info/bcp14) when, and only
when, they appear in capitals.

terms from rfc 0001 and rfc 0002 keep their meaning.

_owasp ten_ the [owasp top 10:2025](https://top10.owasp.org/2025/). the floor.

_tech stack_ a kind of system a change touches, like shell, terraform or a
mobile app. not the pr stack.

_checklist_ a ruleset's list of known security mistakes for one tech stack,
added as we find them.

_trust boundary_ where data or control passes between things trusted
differently, either way, like user input coming in or a secret going out to a
log. a diff crosses one when it touches what passes, its check, or what it
reaches.

_edge-case inputs_ 0002 §2.4.4's `boundaries` category (nil, empty, zero, max),
renamed here so it can't be read as a trust boundary.

_fail closed_ when a check breaks or can't decide, it says no. the opposite is
failing open (owasp a10).

_threat model_ each trust boundary, what can go wrong there, and what we do
about it.

_security review_ a fresh-context run that attacks the work for security. the
design security review runs at rfc, the code security review at refine.

## 1. motivation

0002 §2.4.4 reviews security as "owasp top 10 for what the diff touches".

how cute.

so, problem is - i work across many kinds of stacks and system architectures.

i DO NOT want to constrain myself solely to owasp.

0002 §2.4.4 also only reviews after the code exists, so a glaring hole in the
design waits for scrutiny until we've already burned an execution cycle on
(_potentially_) the _wrong thing_.

i want a security review before _and_ after - each with a clean context. first
we must try to root out the flaws in the design, then we check the seams once
the code is wired.

## 2. specification

owasp's threat modeling cheat sheet asks four questions:

1. what are we working on?
2. what can go wrong?
3. what are we going to do about it?
4. did we do a good enough job?

the rfc's threat model answers the first three.

the design security review asks the fourth of the design, before there's a
single line of code written.

refine and the code security review ask it of the implementation.

### 2.1 which work gets one

- all work `MUST` get both security reviews, unless the owner skips one or both.
- only the owner `MAY` skip, with a one-line reason from the problem statement.
- auth, secrets or trust work `MUST NOT` be skipped, and a skip `MUST` fall away
  when the work turns out to touch them.
- check (audit): by hand, each skip, its reason and the owner's word are in the
  bean log.
- check (hard, _mhq_): `senzu check` fails on a PR that leaves refine with
  neither a saved code security review nor a skip, for beans that enter refine
  after it lands.

### 2.2 the floor (updates 0002 §2.4.4)

this replaces "owasp top 10 for what the diff touches" in 0002 §2.4.4.

- refine and both security reviews `MUST` cover at least the owasp ten, plus the
  checklist for each tech stack the work touches.
- each review's report `MUST` give each of the ten a line, and refine's
  categories line `MUST` name each tech stack with its checklist or
  `no checklist`.
- a list `MUST NOT` stand in for walking each trust boundary.
- check (audit): by hand at refine's handoff, the ten lines and the categories
  line.
- check (audit, _mhq_): eval: a terraform diff makes a bucket public, with no
  checklist, and refine finds it under a02. with a shell checklist, refine names
  it and finds a seeded env leak.

### 2.3 how both reviews run

- each `MUST` run in a fresh context with only local read tools.
- the bean log `MUST` hold the hash of what each one read, and the bean store
  `MUST` keep each report as written.
- a boundary the threat model misses, one that fails open, a threat with nothing
  done about it, and a planned fix missing from the code `MUST` each be a
  finding.
- every security finding `MUST` get the owner's call before alignment or
  refine's handoff. the agent `MUST NOT` make it.
- a run that didn't finish, or skipped a boundary the threat model names,
  `MUST NOT` count.
- check (hard, _mhq_): `make lint` fails when the review agent grants more than
  local reads.
- check (audit): by hand, each report is finished and covers its boundaries,
  each finding has the owner's call, and the log holds the hash.
- check (audit, _mhq_): eval: 0002 §2.2's data-rule eval runs through both
  reviews.

### 2.4 at rfc (updates 0002 §2.4.2)

- unless skipped, the rfc `MUST` hold a threat model, and the design security
  review `MUST` run before the owner aligns it. it `MUST` be its own run, handed
  what the adversarial review gets.
- it `MUST` attack each trust boundary in the design, for what can attack it,
  what that reaches, and whether it fails closed.
- an edit after the review that changes a boundary or a fix `MUST` get one more
  run, never a third.
- check (audit): by hand at alignment, the threat model, and in the bean log
  what the review was handed and a line for each boundary.

### 2.5 at refine (updates 0002 §2.4.4)

- refine `MUST` review the whole diff for security, and count a boundary it
  can't rule out as crossed.
- refine's handoff `MUST` give each boundary the diff crosses a line, for what
  can attack it, what that reaches, whether it fails closed, and `gap` if the
  threat model misses it. or it says none are crossed.
- unless skipped, the code security review `MUST` run at any risk level, handed
  only the diff, the aligned threat model and the checklists. at high or
  critical it's one of 0002 §2.4.4's scopes, with no ten-finding cap.
- it `MUST` attack each boundary the diff crosses, and report each fix from the
  threat model it can't find.
- check (audit): by hand at refine's handoff, each boundary's line, and in the
  bean log what the review was handed and its findings.

### 2.6 seams that find or rate (updates 0002 §2.3)

house rules apply unless a rule says otherwise.

- a filled `ground.requirements`, `rfc.review`, `refine.risk`, `refine.review`
  or `refine.false-positives` `MUST` run its inline default too.
- its tool `MAY` add findings or raise a rating, and `MUST NOT` drop, soften or
  lower what the default gives.
- `execute.commit-message` and `pr.compose` still run their tool in place of the
  default.
- check (hard, _mhq_): senzu-rs tests: `senzu config` shows each of the five,
  when filled, as its default plus its tool.
- check (audit, _mhq_): eval: with each of the five filled by a tool that
  returns nothing, drops everything or rates low, each phase's eval set still
  passes, and refine still finds the seeded env leak.

## 3. security considerations

this guards the skip and both reviews.

| trust boundary              | what can go wrong                                       | what we do about it                                                                      |
| --------------------------- | ------------------------------------------------------- | ---------------------------------------------------------------------------------------- |
| the work to a skip          | the agent or the work talks the owner into a skip       | only the owner skips, never auth, secrets or trust (§2.1)                                |
| author to each review       | the author's context or text in the work steers it      | fresh context, the data rule, local reads only (§2.3)                                    |
| threat model to each review | it misses a boundary                                    | both walk every boundary anyway (§2.4, §2.5)                                             |
| each review to the owner    | findings get dropped, or a half run passes              | saved as written, the owner calls each one, half runs don't (§2.3)                       |
| a report to the state repo  | a quoted secret gets committed                          | no secret is logged or committed (0001 §2.3)                                             |
| reviewed to shipped         | later changes go unreviewed                             | delta refines, one more rfc run, hashes in the log (§2.3 to §2.5)                        |
| lists to refine             | a list passes as the whole review                       | a line per owasp item, `no checklist` named, boundaries walked (§2.2)                    |
| a ruleset's tool to a seam  | it switches off or lowers our review, or sends code out | the default always runs and the tool only adds (§2.6), allowed services only (0002 §2.3) |

what this doesn't protect:

- a review can still miss things, and a wrong skip loses one.
- the owasp ten are web-first, so a stack with no checklist leans on the
  boundary walk.
- the agent writes each review's brief and the log, and saves the report.
- a diff that changes agent instructions may reach its reviewer as instructions.
- a dependency's own code isn't in the diff.
- every check on what a review found is an audit.

## 4. operational considerations

- verify: each check in §2, plus `make lint test` in dotfiles and senzu-rs.
- each review is handed its diff as a file, since it has no shell.
- 0002's ten-finding eval skips the code security review.
- the evals wait on the eval runner (0002 §2.5). until then, only the by-hand
  checks look at what a review found.
- a new checklist is a ruleset change. a new owasp edition is a short rfc.
- live check: new work shows both saved reports, or a skip, in its bean log.
- refine keeps the owasp wording and `boundaries` until its rewrite.
- rollback: revert this commit and 0002 stands. if more is built, take out what
  cites 0003, restore refine's owasp line, remove the review agent, its lint and
  the checklist skill, revert the senzu-rs check and seam change and reinstall
  senzu, and run `make agents`.
- status: as rfc 0001 §4.

## 5. references

- [rfc 0001](0001-house-rules.md): house rules
- [rfc 0002](0002-senzu.md): skill shape
- [bcp 14](https://www.rfc-editor.org/info/bcp14): rfc 2119 and rfc 8174
- [owasp top 10:2025](https://top10.owasp.org/2025/): the floor
- [owasp threat modeling cheat sheet](https://cheatsheetseries.owasp.org/cheatsheets/Threat_Modeling_Cheat_Sheet.html):
  the four questions

## 6. stack

one dotfiles PR, this rfc. after it merges, in 0002's stack:

1. the review agent and its lint, before the rfc skill's rewrite.
2. the phase skill rewrites, with seams that add, and the checklist skill.
3. the review-or-skip check and seams that add in senzu-rs, beside 0002's seams
   and risk check.
