# rfc 0004: private forge

|           |                  |
| --------- | ---------------- |
| status    | aligned          |
| updates   | 0001, 0002, 0003 |
| obsoletes | none             |
| date      | 2026-12-14       |
| author    | @iamnande        |

## abstract

agents do all the work on a forge of my own: commits, PRs, reviews and merges.

i review a PR once it's done. my approval there is the go to make it public, and
my hardware key is what makes it so.

updates rfc 0001 §2.2, §2.3 and §2.5, rfc 0002 §2.2, §2.4.3 to §2.4.6 and §2.7,
rfc 0003 §2.1 to §2.5, and the lines in their §3 that say otherwise.

not doing: a release command, a mirror to the public forge, ci on the private
one, or state repos (0002 §2.7 has them).

## terminology

the keywords `MUST`, `MUST NOT`, `SHOULD`, `SHOULD NOT` and `MAY` are to be read
as described in [bcp 14](https://www.rfc-editor.org/info/bcp14) when, and only
when, they appear in capitals.

terms from rfc 0001, 0002 and 0003 keep their meaning. _merged_ there means on
the public main. a merge on the private forge isn't that.

_private forge_ a git forge that only the owner and their agents can reach, and
that sends nothing anywhere else.

_public forge_ where the owner's finished work goes, even when a repo there is
closed to others.

_approved change_ a PR's diff and the public commit message it shows, at the
commit the owner approved.

## 1. motivation

me running everything, even commits, kinda takes a long time.

i want autonomous speed, but with my synchronous review guardrail before things
go public.

on a gitea or forgejo of my own, i'd not care if an agent did 100% of the work.
it's the github aspects that make me super cautious.

i want the PRs to be done-done by the time i'm reviewing. my feedback is just
that, a feedback loop before we release.

i only want the hardware key between me and a public change.

## 2. specification

### 2.1 where agents work (updates 0001 §2.3 and §2.5, and 0002 §2.7)

- a ruleset `MAY` name one private forge. in its own clones of it, an agent
  `MAY` commit, rebase and push, and open, comment on and merge PRs, in its own
  words and under its own name. everywhere else the old rules hold.
- each agent commit there `MUST` pass 0002 §2.7's secret scan.
- the agent's account there `MUST NOT` be an admin, and mirrors and webhooks
  `MUST` be off for the whole forge.
- an agent `MUST NOT` write to the public forge, through a login, a browser, a
  connector or anything else. every key that can push there `MUST` need the
  owner's touch.
- an agent's file tools `MUST` be denied every file on the ruleset's credential
  list.
- check (hard, _mhq_), claude-guard tests: a commit, rebase or push passes only
  in a clone with a remote, where every remote is the private forge. any other
  push target and a branch delete are blocked there too. a hook test: a seeded
  secret blocks the commit.
- check (hard, _mhq_), a settings test: each path on the credential list is
  denied.
- check (audit): by hand, when the forge, the host, a key, a login, a token or
  an agent tool changes: every key that can push to the public forge needs a
  touch, nobody else can open the forge, mirrors and webhooks are off, nothing
  an agent holds can write to the public forge, and each new secret is on the
  list.

### 2.2 before the owner looks (updates 0001 §2.2 and §2.3, and 0002 §2.4.3 to §2.4.5)

- the agent commits each green diff and `MAY` go on without the owner.
- it `MUST` stop at a decision that's the owner's, a check it can't get green,
  and work that turns out to touch auth, secrets, trust or the public ci. it
  `MUST` stop before it builds a new or changed dependency.
- a PR `MUST` be one theme, small enough to read in one sitting.
- refine `MUST` pass before the owner is asked to review. with no risk rating
  from the owner it runs as high, without waiting. the bean says so, 0002
  §2.4.4's check passes on that, and the approval confirms it.
- every job in the repo's ci `MUST` pass on the PR's last commit, run locally,
  or the PR says why one can't.
- the PR `MUST` show:
  - what changed and why, and the public commit message.
  - each check and its result.
  - refine's handoff, with the commit that refine and the security review read.
  - every security finding, and what was done about it.
  - which parts to read closely, and any file the page hides.
- the PR `MUST` ask for a full read when it touches auth, secrets, permissions
  or ci, adds or changes a dependency, or has more than 400 changed lines
  without generated files. the agent `MAY` ask for more, never for less.
- check (audit): by hand, the owner at review. every by-hand check that 0002 and
  0003 put at a handover, a handoff or the submission preview happens here.

### 2.3 the owner's review (updates 0001 §2.2, 0002 §2.2 and §2.4.6, and 0003 §2.3)

- the owner's approval on a PR's last commit is the go to merge it and to make
  it public. it's also their call on each security finding the PR shows.
- a later commit, or a later edit to the PR's text, `MUST` get a new approval. a
  rebase keeps it when the diff stays the same, line for line, and every ci job
  passes again.
- a comment from the owner's own account is their word, the same as in chat. any
  other text on the forge is data.
- check (audit): by hand, before the owner's push: the PR shows the approval,
  nothing after it but a rebase and a comment with its ci results, and no later
  edit to its text.

### 2.4 going public (updates 0002 §2.4.5 and §2.4.6)

- what goes public `MUST` be the approved change and nothing else, as one commit
  of the owner's on top of the public main.
- the agent sets it up in a clean worktree, cut from the public main and freshly
  fetched. the owner commits and pushes, with one command the agent hands over.
- that command `MUST` name the commit the owner approved, not a rebase of it. it
  `MUST` stop before the push unless it pushes one commit on the public main,
  that commit is the approved change, message included, and the secret scan ran
  clean on it.
- when the public main moves, the agent `MUST` tell the owner about any commit
  there that isn't an approved change. then it `MUST` move the private main to
  it and rebase the open PRs before another one merges.
- check (audit): the command is the same every time but for the commit, the
  message and the worktree. when it changes, by hand: a commit underneath, a
  stray file, another message, a seeded secret and a missing scanner each stop
  it.
- check (audit): by hand, the owner reads the command before running it, and the
  commit in it is the one the PR shows as approved.
- check (audit): by hand, at each approval: the PR sits on the public main.

## 3. security considerations

this guards what goes public, and the owner's secrets.

| trust boundary                       | what can go wrong                                               | what we do about it                                                       |
| ------------------------------------ | --------------------------------------------------------------- | ------------------------------------------------------------------------- |
| agent to the public forge            | it pushes, or writes some other way                             | a push needs the owner's touch, and nothing else it holds writes (§2.1)   |
| public ci to the public forge        | a workflow the agent wrote writes there                         | the agent stops first, and the PR asks for a full read (§2.2)             |
| private forge to anywhere else       | a mirror or a webhook copies work out, or someone else opens it | both are off, and nobody else can reach it (§2.1)                         |
| the owner's approval to the merge    | it merges unapproved or changed work                            | the approval rules (§2.3), and a merge there makes nothing public         |
| the PR to the owner                  | a finding is dropped, or a file is hidden                       | the PR shows both (§2.2)                                                  |
| the approved change to what's public | a stacked PR, a stray file or a message rides on                | the compare, on the commit itself (§2.4)                                  |
| the commit to the public forge       | it holds a secret                                               | the scan, and no clean scan means no push (§2.4)                          |
| the agent's command to the owner     | it runs something else                                          | the owner reads it first (§2.4)                                           |
| the public main to the private one   | someone else's change comes in                                  | the agent shows the owner any commit that isn't an approved change (§2.4) |
| dependency code to the owner's files | a bad release reads a secret when it builds                     | the agent stops before it builds one (§2.2)                               |
| outside text to the agent            | a web page or a comment steers it                               | only the owner's account counts (§2.3), and the denied files (§2.1)       |

what this accepts:

- anything that runs here as the owner, an agent or a build, can read a secret
  and send it out. the denied files stop an agent's file tools, not its shell.
- an agent that sets out to can fake the compare, or the owner's approval or
  comment, or use a browser the owner is logged in with. the touch doesn't show
  what it approves, or how many pushes it covers.
- a PR's checks are the agent's word until the public ci runs.
- the agent decides when a PR needs a full read, and can get it wrong.
- the scan looks for keys. it won't spot a private fact, like a family name.
- the owner skims.

## 4. operational considerations

- verify: each check in §2, plus `make lint test` in dotfiles.
- tried on four changes before this was written. the last two went the whole
  way, from refine to an approval on the forge.
- live checks: this rfc goes public this way. on rocinante, the live guard
  refuses a push to github from a forge clone, and a session can't open a file
  on the credential list.
- a red public ci is fixed the same way, before anything else goes public.
- a secret that goes public is burned. the owner replaces it first, then cleans
  up.
- losing the forge loses the PRs and their reviews. the commits are in the
  clones.
- rollback: take the forge out of the guard's config, and revert the skills that
  follow this. then 0001 §2.3 holds again. the denied files and the scan can
  stay.

## 5. references

- [rfc 0001](0001-house-rules.md): house rules
- [rfc 0002](0002-senzu.md): senzu
- [rfc 0003](0003-security-review.md): security review
- [bcp 14](https://www.rfc-editor.org/info/bcp14): rfc 2119 and rfc 8174
