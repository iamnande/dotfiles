# rfc 0005: capsules

|           |            |
| --------- | ---------- |
| status    | aligned    |
| updates   | 0002       |
| obsoletes | none       |
| date      | 2026-12-23 |
| author    | @iamnande  |

## abstract

a bean can go inside another bean, and the outer one is its capsule.

this rfc sets the two fields that make that work, what `senzu check` holds them
to, and how `senzu ls`, `senzu show` and the tui draw it.

not doing: collapse in the tui, rolling up phase or progress, sprint and backlog
views, an archive, or trackers. sorting the beans i have into capsules is its
own work, after this ships.

## terminology

the keywords `MUST`, `MUST NOT`, `SHOULD`, `SHOULD NOT` and `MAY` are to be read
as described in [bcp 14](https://www.rfc-editor.org/info/bcp14) when, and only
when, they appear in capitals.

terms from rfc 0001 and 0002 keep their meaning, _check_ and its tiers included.
`senzu check` is always written out.

_its capsule_ the bean that a bean is in.

_capsule_ any bean with beans in it, at any level.

_loose bean_ a bean in no capsule.

_whole capsule_ everything in a capsule, all the way down.

_fold_ putting a bean in a capsule. _unfold_ takes it out.

_level_ how big a bean is. from the top, they are initiative, feature, story and
task.

_power up_ moving a bean up a level so beans can fold into it, like a story
powering up to a feature.

_open bean_ a bean whose phase isn't done.

_broken bean_ a file in the beans dir that senzu can't load as a bean.

_shown priority_ the higher of a bean's own priority and the highest one among
the open beans in its whole capsule.

_downstream_ the open beans in a whole capsule, and how many there are.

_context row_ a capsule the tui draws only because a bean in it matched.

updates rfc 0002 §2.4.1 and §2.7.

## 1. motivation

on 11-23 i squashed a pile of beans into a few big ones, because a flat list of
everything was too much to look at. the list got short, and the beans got huge.

every item now carries a `(from some-bean)` tag so i know where it came from.
seven releases share one phase and one next step, so senzu can only tell me
where one of them stands.

i want to put a bean inside another one without pouring its guts out.

## 2. specification

### 2.1 the fields

- every bean `MUST` have both fields, loose ones included. `level` is how big it
  is. `capsule` is the slug of its capsule, and `null` on a loose bean.
- the bean schema `MUST` go to 3. a senzu that reads 2 refuses these beans and
  says to upgrade, and the new one refuses the old ones and says to migrate.
- a capsule `MUST NOT` list what's in it. that's found by reading the beans, so
  the two sides can't disagree.
- a capsule `MAY` exist only to group other beans.
- a fold or an unfold `MUST NOT` change what either bean says about its own
  work.
- check (hard, _mhq_), senzu-rs tests: a schema 2 bean fails `senzu check` and
  the message says to migrate. a schema 3 bean fails it with either field left
  out. a bean that lists its contents fails it as an unknown field.
- check (audit): by hand, the owner reads the first fold's diff. only `capsule`,
  `level` and a log line changed.

### 2.2 what `senzu check` fails

- `capsule` `MUST` be `null` or name a bean in the same beans dir.
- `level` `MUST` be one of the four.
- the level of a bean in a capsule `MUST` be below its capsule's. levels `MAY`
  skip, so a task can sit right in an initiative. a task holds nothing, and a
  loop can never pass.
- `next` `MUST` say something on every bean, capsules included. spaces alone
  count as blank.
- when `capsule` isn't what it was in the last commit, and it had named a bean
  there, the bean `MUST` have a log entry that's new since that commit and names
  the old capsule.
  - outside a git repo, before the first commit, and on a bean the last commit
    doesn't have, there's nothing to compare, so this passes.
  - when there is a last commit and it can't be read, `senzu check` `MUST` fail
    and say so.
- each failure `MUST` name the bean to fix and the reason. a missing capsule or
  a wrong level is reported on the bean inside.
- a failure about `capsule` or `level` `MUST` say to point the bean at a real
  capsule or ask the owner, and `MUST NOT` suggest dropping or clearing the
  field.
- when a capsule is a broken bean, only that file `MUST` be reported, not every
  bean in it.
- these `MUST` be warnings, and `MUST NOT` fail `senzu check`:
  - a done capsule with open beans in it.
  - the same text in the `context`, `decisions` or `open` of two beans. case,
    spacing and a `(from some-bean)` tag in front don't count as a difference.
    the warning names both beans. a reworded copy gets past it.
- check (hard, _mhq_), senzu-rs tests: one seeded bean for each failure above,
  including a bean in itself, a loop of two, a level of `epic`, a `capsule` of
  `../../x`, and a number and a control code in each field. each exits 1 and
  names the bean, and no message suggests dropping a field. a broken capsule
  gives one line. both warnings exit 0, the copy with and without a tag.
- check (hard, _mhq_), senzu-rs tests, in a seeded git repo: a `capsule` set to
  `null`, and one moved to another bean, each fail with no new log entry, with a
  new one that doesn't name the old capsule, and with an old one that does. each
  passes with a new one that names it. a last commit that can't be read fails.
  each of the three cases with nothing to compare passes.

### 2.3 the order of writes

- each write in a fold, an unfold, a power up, a rename or a delete `MUST` leave
  `senzu check` passing (0002 §2.2). this order does it, starting from a
  `senzu check` that passes:
  - power up: the highest bean goes first. going down a level starts at the
    lowest.
  - fold: the capsule powers up if it's too low, then the bean gets its
    `capsule`, with a lower level in the same write if it needs one.
  - unfold: `capsule` goes to `null`, with a log line naming the old one. the
    level stays.
  - rename: with the bean's tab closed and the new slug free, write it under
    that slug, with a log line naming the old one. point each bean in it at the
    new one, with a log line there too, then delete the old file.
  - delete: unfold or move everything in it first.
- check (hard, _mhq_), senzu-rs tests prove the order works: each of the five
  runs one file at a time on fixtures, a fold into a story that's already in a
  feature included, and `senzu check` passes after every write.
- check (soft, _mhq_): the hook from 0002 §2.2 runs `senzu check` after each
  write it can see, and hands a failure back. it can't see shell writes, so
  §2.8's hook is the one that stops them.
- check (audit): by hand at the handoff, a rename left one file.

### 2.4 reading a capsule that's wrong

- `ls`, `show`, `open` and the tui `MUST` still show a schema 3 bean that fails
  §2.2. it `MUST NOT` disappear because of what's in the two fields, or because
  one is missing.
- when a bean's hold on its capsule fails §2.2, for any reason but the log
  entry, reading `MUST` ignore its `capsule` and draw it as a loose bean. it
  lends no priority and isn't downstream of anything. so the tui is never more
  than four deep, and reading always finishes.
- `ls` `MUST` warn on stderr about each one, and the tui `MUST` count them in
  its status line.
- `show` and `open` on one bean `MUST NOT` fail because another bean is broken.
  `show` `MUST` warn on stderr when there's a broken bean in the dir, since it
  can't tell which capsule that one is in, and about each bean that names this
  one as its capsule and fails §2.2.
- in every command and the tui, anything from a file that goes in a warning, a
  failure or a list row `MUST` be escaped and stay on one line, file names
  included.
- check (hard, _mhq_), senzu-rs tests, on `ls` and on the tui's board: a missing
  capsule, a broken one, a bean in itself, a loop of two, a wrong level, a
  missing level, a missing `capsule`, `epic`, either field twice in one file,
  and a chain of six with no levels. each lists every bean once and warns or
  counts it, and `ls` exits 0. a blank `next` still lists. `show` and
  `open --dry-run` exit 0 with a broken bean beside them, and `show` names it.
- check (hard, _mhq_), senzu-rs tests: `ls`, `show` and `senzu check` with a
  newline and a control code in a file name, a `phase`, an unknown field's name
  and a `next`, and `senzu check` with them in text that two beans share. no raw
  control code comes out, and each warning and row is one line.

### 2.5 the lists

`ls` is flat, and the tui is where the nesting shows.

- `ls` on a terminal `MUST` be a table with one row per bean and no nesting. it
  gains `level`, `capsule` and `downstream`. which beans it lists, their order
  and the priority it shows stay as they were before this rfc.
- both `MUST` show the downstream count of each capsule. a filter `MUST NOT`
  change it.

the rest is the tui's:

- loose beans sort by shown priority, then slug. the beans in a capsule come
  right under it, two spaces further in, sorted the same way. a done bean with
  no open bean in it comes last among its neighbors.
- a bean `MUST` keep its own priority in its file. where the shown priority is
  higher, the tui `MUST` show that one with a `*`, like `high*`.
- the default filter `MUST` go by shown priority, so a medium capsule with a
  high bean in it shows.
- a bean that matches `MUST` bring every capsule it's in along. one that doesn't
  match by itself is a context row, and it `MUST` be drawn dimmer. a filter
  `MUST NOT` land the selection on a context row when a match is there.
- enter `MUST` open the selected bean and no other, context rows included. it
  `MUST` read that bean's file again and launch from what it says now. it
  `MUST NOT` launch when that read fails for any reason, or the bean is done.
- a bean `MUST NOT` be listed twice.
- check (hard, _mhq_), senzu-rs tests on `ls`: the table's rows and order match
  saved output from before once the new columns are out. the count takes in all
  four levels, leaves out done beans, takes in an open bean in a done capsule,
  and is the same with `--priority` and without.
- check (hard, _mhq_), senzu-rs tests on the tui: the order and indent at all
  four levels, the same count as `ls`, `*` on a borrowed priority and none from
  a done bean, a high bean in a medium capsule by default, a done capsule with
  an urgent bean above a loose high one, the selection and enter on both kinds
  of row, and enter on a bean that was deleted, broken, finished or moved to
  another phase since the last load.

### 2.6 for skills and scripts

- `ls --json` `MUST` stay one flat array holding only the beans that match, in
  the order they had before this rfc.
- each row's `priority` `MUST` stay the bean's own, and the shown one `MUST NOT`
  be in the json. rows gain `level`, `capsule` and `downstream`. `capsule`
  `MUST` be `null` when the hold fails (§2.4), and `level` is `null` when it
  isn't one of the four. `downstream` is a number, 0 on a bean with nothing in
  it.
- a field that's there today `MUST NOT` change its name or meaning.
- `show` on a capsule `MUST` list the beans right inside it with the slug, phase
  and `next` of each, done ones included. each line `MUST` start with the slug
  of the bean it came from.
- `show --json` gains those as `beans`, and `unsure`, the count of beans `show`
  warned about (§2.4). an empty `beans` only means nothing's in it when `unsure`
  is 0.
- `show --json` gains `capsule` beside `bean`, with the same rule as in `ls`.
  the one inside `bean` is what the file says, unchecked, and a skill `MUST NOT`
  use it.
- check (hard, _mhq_), senzu-rs tests: the exact json for a loose bean, a bean
  in a capsule and a capsule, a `null` `capsule` for each wrong one in §2.4, in
  `ls` and `show`, and an `unsure` of 1 beside a broken bean and beside one that
  names this capsule with no level.
- check (hard, _mhq_), dotfiles tests: a skill that reads `bean.capsule` fails,
  proven with a seeded one.

### 2.7 the skills (updates 0002 §2.4.1)

- ground `MUST` give each new bean a level, and `capsule`, `null` or not.
- ground `MUST` fold with the fields, in §2.3's order. it `MUST NOT` copy a
  bean's items into another bean.
- check (hard, _mhq_): §2.1 and §2.2 fail a bean without the fields.
- check (audit): by hand, the owner at ground's handoff: a fold is `capsule`,
  maybe a level, and a log line. ground runs `senzu check` there and lists its
  copy warnings (§2.2), since a hook that passes stays quiet.

### 2.8 the commit hook (updates 0002 §2.7)

- the commit hook of a state repo that holds beans `MUST` run `senzu check` on
  the beans as they are on disk, on every commit, and `MUST` stop the commit
  when it fails or can't run.
- it `MUST` check the beans in the repo being committed, whatever the config or
  the env says.
- check (hard, _mhq_), dotfiles tests: a commit is stopped by a broken bean, by
  a lost capsule with no log entry, and with no senzu installed. it goes through
  when the beans pass. a config and an env that point at another beans dir
  change none of that.

## 3. security considerations

this guards what's in the beans, and what gets launched from them. it adds no
login, no key, no network and no writes. senzu still only reads, and what's new
to read is the last commit of the beans.

| trust boundary                                               | what can go wrong                                                                                   | what we do about it                                                                                                      |
| ------------------------------------------------------------ | --------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------ |
| a bean's `capsule` to the disk                               | a value like `../../x` is used as a path and reads outside the beans dir                            | senzu only compares it with slugs it already read (§2.2), and the json skills use never hands out one that failed (§2.6) |
| a bean file to senzu                                         | a loop hangs every command, or a bad value hides a good bean                                        | a hold that fails is ignored, and the bean is drawn loose with a warning (§2.4)                                          |
| a bean file to the terminal, or to a session on another bean | a control code or a newline fakes a warning or another bean's row                                   | what comes from a file is escaped and stays on one line, in every warning, failure and row (§2.4)                        |
| one bean to another's session                                | a bean names any capsule it likes, and its `next` lands in the session that runs `show` on that one | each line starts with the slug it came from (§2.6), and it's data, like everything an agent reads (0002 §2.2)            |
| `show` to a delete                                           | a broken bean, or one with a bad level, makes a full capsule look empty                             | `show` warns and counts it (§2.4, §2.6), and the commit is stopped while a bean points at nothing (§2.8)                 |
| the list to what gets launched                               | enter opens another bean, or one that was renamed or finished since                                 | nothing is borrowed but the priority, and enter launches from a fresh read or not at all (§2.5)                          |
| one bean to another's priority                               | a bean marked urgent pulls its whole capsule to the top of the tui                                  | the `*` shows it's borrowed, the bean is under it, and a hold that fails lends nothing (§2.4, §2.5)                      |
| `ls --json` to a skill                                       | a skill takes a borrowed priority for a real one, or acts on a bean that didn't match               | neither is in the json (§2.6)                                                                                            |
| a failing `senzu check` to a session on another bean         | it gets handed a fold it knows nothing about, and clears the field to get to green                  | the message says what to do instead, clearing it fails without a log line (§2.2), and a commit can't skip that (§2.8)    |
| the last commit to `senzu check`                             | it can't be read, so a lost fold passes                                                             | that fails, and only a dir with nothing to compare is let through (§2.2)                                                 |
| the env and the config to the commit hook                    | they point `senzu check` at another beans dir, and a bad bean lands                                 | the hook names the dir itself, and stops the commit when senzu isn't there (§2.8)                                        |
| a rename                                                     | it lands on a slug that's taken, or stops halfway and leaves two                                    | the slug has to be free, and the log line names the old one (§2.3)                                                       |
| new beans to an older senzu                                  | it reads them wrong, and an agent there undoes the fold                                             | the schema number makes it refuse them and say to upgrade (§2.1)                                                         |
| the migration                                                | it stops halfway, or gets a bean wrong                                                              | it's built and checked on a copy first, and lands as one commit (§4)                                                     |

what this accepts:

- anything that can write a bean can already change what an agent is told to do
  next. a capsule lets it do that from its own file, so the other bean's diff
  shows nothing.
- the rest of a bean's text reaches the terminal the way it does today, when you
  `show` that bean.
- an agent can clear a `capsule` and write the log line that lets it. then it's
  on the record, which is the point.
- a renamed bean has no earlier version under its new slug, so a `capsule` it
  loses in the rename isn't caught.
- one broken bean stops every session's commits in that repo until it's fixed.
- between two writes, a reader can see a fold half done. it's still a valid list
  (§2.3).

## 4. operational considerations

verify:

- each check in §2.
- `make format-check lint test deny` in senzu-rs, and `make lint test` in
  dotfiles.

rollout, on each machine that has its own beans, in this order. the work mac
goes through it by itself.

1. the owner settles a level for every bean, done ones included, and closes the
   bean tabs.
2. install the new senzu. it refuses every bean until step 3 lands.
3. migrate in one pass: on a copy of the beans, set the schema, `level` and a
   `null` `capsule` on each, and run the new `senzu check` on the copy. once it
   passes, the copy replaces the beans, `senzu check` runs again, and it's one
   commit.
4. the ground change and the commit hook go live.
5. the first bean folds.

live checks:

- on rocinante, `senzu ls` has the same beans in the same order as the old
  senzu's.
- a commit with a broken bean is stopped, then the bean is put back.
- the first real fold shows up nested in the tui and counted in both lists,
  `senzu check` passes, and korin's daily view still runs.

rollback, last step first:

- take the ground change and the commit hook back out.
- run the migration backwards, on a copy too: take `capsule` and `level` out of
  every bean and set the schema to 2. every bean is whole without them, since a
  fold copies nothing.
- install the older senzu, and run its `senzu check` on that copy before it
  replaces the beans.

status: as rfc 0001 §4.

## 5. references

- [rfc 0001](0001-house-rules.md): house rules
- [rfc 0002](0002-senzu.md): senzu
- [rfc 0003](0003-security-review.md): security review
- [bcp 14](https://www.rfc-editor.org/info/bcp14): rfc 2119 and rfc 8174
- [senzu-rs](https://github.com/iamnande/senzu-rs): the cli and tui

## 6. stack

these `MAY` split, merge or reorder without a new rfc.

### dotfiles pr 1: the capsules rfc

1. `rfc(0005)`: capsules. checks: prettier, both reviews and alignment.

### senzu-rs pr 1: capsules

one PR and not a thin slice first, since nothing gets installed until all of it
is in. the owner tries `ls` after the second commit, before the rest is built.

1. `feat(bean)!`: schema 3, the two fields, and `senzu check` across beans.
   checks: the tests for §2.1 to §2.4 that aren't about the last commit, `show`
   or the tui.
2. `feat(ls)`: the new columns and the json. checks: the tests for §2.5 and §2.6
   that name `ls`.
3. `feat(check)`: the last commit, and the copy warning. checks: their tests in
   §2.2.
4. `feat(show)`: the beans in a capsule. checks: the `show` tests in §2.4 and
   §2.6.
5. `feat(tui)`: the nested list. checks: the tui tests in §2.4 and §2.5.

### dotfiles pr 2: ground folds with fields

1. `feat(agents)`: the state format, folding in senzu-ground, and the
   `bean.capsule` test. checks: `make lint test`, and §2.7 by hand.
2. `feat(git)`: the commit hook runs `senzu check`. checks: §2.8's tests.

it goes live after the migration, since both need schema 3.
