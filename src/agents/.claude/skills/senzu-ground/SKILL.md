---
name: senzu-ground
description:
  senzu phase 0. grounds a ticket or topic (open questions, ambiguities, shared
  terms, prior art) and creates the senzu state file.
argument-hint: "<issue-id | topic>"
disable-model-invocation: true
---

# ground

understand the problem before planning it.

## start

1. `<slug>` is the issue id, else 1-3 kebab-case words. run `senzu show <slug>`.
   if it finds a bean, resume it. if not, create `<slug>.json` in the beans dir
   (`senzu config`), in the state format below.
2. fetch the issue, if there is one.

## work

- ground `MUST` read the issue before anything else, when there is one (0002
  §2.4.1).
- every open question `MUST` go in `open`. ground `MUST NOT` exit with one the
  owner hasn't seen (0002 §2.4.1).
- key terms, nouns and verbs both, `MUST` be agreed with the owner and recorded
  in `decisions` (0002 §2.4.1).
- ground `MUST` look for prior art in the affected repos, and record those repos
  in `repos` (0002 §2.4.1).

an assumption is an open question too. answer what the code and docs can answer,
and take the rest to the owner. what prior art turns up goes in `context`.

## sweeps

both sweeps are the seam `ground.requirements`. the first two rules are its
default.

- the implicit-requirements sweep `MUST` run. it looks for what the work needs
  that nobody said: errors, limits, rollback, docs, who else it touches (0002
  §2.4.1).
- the ambiguity sweep `MUST` run. each term or requirement that reads two ways
  goes in `open` until the owner settles it (0002 §2.4.1).
- when a ruleset fills the seam, both default sweeps `MUST` still run. its tool
  `MAY` add to what they find, and `MUST NOT` drop or soften any of it (0003
  §2.6).

## state format

```json
{
  "schema": 2,
  "slug": "<slug>",
  "title": "<title>",
  "phase": "ground | rfc | execute | refine | pr | rollout | done",
  "priority": "urgent | high | medium | low | none",
  "priority_note": null,
  "issue": null,
  "repos": [
    {
      "path": "<absolute>",
      "repo": "<name>",
      "branch": null,
      "base": null,
      "note": null
    }
  ],
  "attachments": [
    {
      "kind": "artifact | issue | link",
      "uri": "<absolute, or relative to the bean>"
    }
  ],
  "prs": ["<pr url> (draft | ready | merged)"],
  "next": { "text": "/senzu-<phase> <slug>: <first action>", "draft": null },
  "context": [
    { "text": "<fact>", "source": "<who said it>", "date": "YYYY-MM-DD" }
  ],
  "decisions": [
    {
      "text": "<decision, with why>",
      "by": "<who decided>",
      "date": "YYYY-MM-DD"
    }
  ],
  "open": [{ "text": "<question or blocker>", "blocks": false, "draft": null }],
  "drafts": [
    {
      "id": "<kebab-id>",
      "title": "<title>",
      "date": "YYYY-MM-DD",
      "body": "<markdown>"
    }
  ],
  "log": [
    { "date": "YYYY-MM-DD", "phase": "<phase>", "text": "<one-line outcome>" }
  ]
}
```

every key is present, and an unknown is `null` or `[]`. repo paths are absolute.

`priority` is the issue's, else ask. `none` is the triage queue.

`source` and `by` name a person, or `agent` for a finding of your own.

`blocks` is true when the item stops `next`.

work product (an email, a calc, a map) is a draft, and `open` and `next` point
at it by `draft` id. the stack is a draft with id `stack`. the rfc is never an
attachment, since senzu finds `<slug>.rfc.md` beside the bean.

## exit

the owner has seen every item in `open`, the scope and terms are agreed, and
both sweeps have run.

## handoff

- the handoff `MUST` list what each sweep found, or "none", and the issue, open
  questions, terms and prior art that ground recorded (0002 §2.4.1).

```markdown
**phase complete: ground**

- issue: <id, or none>
- unsaid needs: <what the sweep found, or none>
- ambiguities: <what the sweep found, or none>
- open questions: <each one, or none>
- terms: <each one agreed, or none>
- prior art: <repo and what's there, or none>

**next: /senzu-rfc** (<one line>). run `/clear` first.
```
