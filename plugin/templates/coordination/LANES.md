# Lanes: <goal>

Goal branch `goal/<name>`, cut from `origin/main`. Only the coordinator edits
this file. A lane reads the common rules, the definition of done and its own
section.

## Current state

<Running | Paused, with the next steps | Releasing>. One line per lane: its
current item, or idle.

## Common rules

- Work only inside your worktree, the `Worktree:` path in your lane section,
  running git as `git -C <that path>`; merge `goal/<name>` before each item.
- Write the test first; one verified commit per item:
  `<lane>: <item> - <one line>`.
- Never push, merge your lane anywhere, open a pull request, or edit another
  lane's files or any coordination file other than your own STATUS file.
- Route questions by `parallel-questions.md`; never stop for an answer.
- Engineering decisions the coordinator makes are added here as
  `- Decided <YYYY-MM-DD>: <decision> (<why>)`.

## Definition of done

An item is done when its test was written first and failed without the
change, every `## Checks` command passes in the lane's worktree (or every
failure is in the item's own new check files, for a `(checks first)` item, or
in a file listed under `## Expected red` whose line is not marked ` (due)`),
the item is committed, and its STATUS file lists it with its evidence.

## Checks

```
# One command per line, run from the worktree root without a shell (filled in at step 6).
```

## Expected red

## Coordinator owns

- `docs/coordination/LANES.md`, `docs/coordination/DECISIONS.md` and
  `docs/coordination/RUN-LOG.md`: coordination files only, never product
  files.
- A file moved to another lane is listed in that lane's Owns as
  `<path> (reassigned from <lane> <YYYY-MM-DD HH:MM>: <why>)`, before any
  lane is told.

## Lane a: <name>

- **Worktree:** <lane worktree>
- **Owns:** `docs/coordination/STATUS-a.md`, <paths>
- **Must not touch:** <the other lanes' paths>
- **Items:**
  1. a1: <item> (checks first) - done when <check>.
     - <check file> until <item>[, <item>...]
  2. a2: <item> - done when <check>.

## Lane b: <name>

- **Worktree:** <lane worktree>
- **Owns:** `docs/coordination/STATUS-b.md`, <paths>
- **Must not touch:** <the other lanes' paths>
- **Items:**
  1. b1: <item> - done when <check>.

## Pool

Spare items. The coordinator writes the owner in "Claimed by" before
messaging that lane, and messages only that lane. A third lane gets a
`## Lane c` section like the two above.

| Item | Done when | Claimed by |
|---|---|---|
| p1: <item> | <check> | - |
