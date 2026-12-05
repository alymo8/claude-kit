# Lanes: <goal> (opened <YYYY-MM-DD> by the coordinator)

> Template. Lives in `docs/coordination/LANES.md` of the repo being built. Only the coordinator edits
> it. Keep it short: the current wave on top, history pruned into `docs/coordination/HISTORY.md` at
> each wrap-up (the reference project's lanes file reached 1,673 lines. Don't repeat that).
> Workers read **the common rules** and **their own lane**, nothing else.

## Current state

- Goal: <one line> · Spec: <link> · Plan: <link>
- Integration branch: `dev` at `<sha>` · `main` at `<sha>`
- Lanes running: <a, b, c> · Lock: see `DB_LOCK.md` · Waiting on owner: see `DECISIONS.md`

## Common rules (all lanes)

1. **Own worktree, own branch, own files.** Worktree `<repo-root>/.claude/worktrees/<lane>` on
   `lane/<lane>`. Edit only the files your lane owns. Use absolute paths and one plain command per
   Bash call (`git -C <worktree> …`).
2. **Sync before each item:** `git -C <worktree> merge dev`. Resolve trivial conflicts in your own
   files. Send anything else to the coordinator.
3. **One verified commit per item:** `<lane>: <item> — <one line>`, with the session's attribution
   line. No push, no PR, no merge. The coordinator merges.
4. **Shared docs are coordinator-only:** `CLAUDE.md`, `LANES.md`, `DECISIONS.md`, the lessons file.
   Write progress, evidence, blockers and proposed doc text in your own `STATUS-<lane>.md`.
5. **Questions:** engineering → decide within your lane, or ask the coordinator if it crosses lanes.
   Business → STATUS + message the coordinator, then take your next item. **Never ask the owner.**
6. **Shared state** (database, deploys, releases, shared build output) → `DB_LOCK.md`. Claim and
   write in two separate tool calls.
7. **IN FLIGHT** paragraph in STATUS before any step that must not be left half-done.
8. **Never stop between items.** List done or blocked → claim a pool row below → still nothing →
   message the coordinator and re-verify your merged items.
9. **Ports** (if the repo runs a dev server): lane a 8081, lane b 8082, lane c 8083. Never the
   owner's default port.
10. **Hard stops (never):** push or merge to `main`, print secrets, delete real data, drop data
    without a copy, lock out every admin.
11. **Wrap-up on "pause":** commit verified work. Put everything else in one
    `WIP: … — do not merge` commit, release the lock, make STATUS "Current" true, stop dev servers,
    and reply with the commit hashes and a clean `git status`.

## Definition of done (every item)

- Checks pass for the changed files (the repo's test, lint, type and build commands; see `CLAUDE.md`).
- Security-touching → `/security-review` or the repo's scan, with no new findings.
- Shared-state change → verified against the live state; the lock log row is written.
- STATUS entry: item, files, evidence (commands and results), follow-ups.

## Lane a: <area> · `lane/a` · Opus

- **Owns:** <paths/globs>
- **Must not touch:** <paths/globs>
- **Items, in order:**
  1. <item> — done when <criteria>
  2. <item> — done when <criteria>

## Lane b: <area> · `lane/b` · Sonnet

- **Owns:** …
- **Must not touch:** …
- **Items, in order:** …

## Lane c (optional): tests and verification · `lane/c` · Sonnet

- **Owns:** `tests/**` (or the repo's test folders)
- **Must not touch:** product code (report failures to the owning lane)
- **Items, in order:** …

## Pool: spare backlog (claim one row: put your lane and the time in "Claimed by")

| # | Item | Fits lane | Claimed by | Done |
|---|---|---|---|---|
| P-1 | | | | |
