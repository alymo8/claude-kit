# Parallel mode pilot: one goal, a coordinator and two lanes

- **Source:** a hand-run pilot on a private product repo, 2026-12-03 to 2026-12-04, from the drafts in [the archived drafts](../archive/2026-12-03-parallel-mode-drafts/)
- **Read:** 2026-12-04
- **Status:** partly acted on

## What it argues

One session that coordinates two or three Agent Teams teammates, each in
its own worktree and owning its own files, builds a multi-part goal with far
less of the owner's attention than driving each part's session by hand.

## Where the kit stands

Before this, every build was one session driving one spec: `/ship` for one
spec, `parallel-tasks` for plan waves inside it, and `/ship-many` for
independent specs whose sessions never talk. The owner's attention scaled
with the sessions they drove.

## What we decided (and what we rejected)

The first slice of backlog entry 4 is `/parallel`
([spec](../../superpowers/specs/2026-12-04-parallel-mode-design.md),
[ADR 0065](../../../knowledge/decisions/0065-parallel-mode.md)), released to
`main` the `/ship` way, with a kit-wide rule that the session which starts
others coordinates them
([ADR 0066](../../../knowledge/decisions/0066-coordinating-sessions.md)).
Rejected: building the drafts directly, parallel mode by default, an owner
"desk" session and a shared-state lock file.

## Learnings from the sessions

- One 12-item analytics spec, 2 lanes: built, reviewed and merged in about 2
  hours of build time with 7 short replies from the owner; the restart test
  passed; about $27 for the first coordinator session.
- The coordinator assembled the shared report itself while a lane sat idle:
  a file several lanes need is now one lane's last item.
- One pool row went to both lanes: a pool row now gets its owner written
  before any lane is messaged.
- The `TaskCompleted` hook kept a failing task open in one probe run and not
  in the other: the merge-time check is the gate, the hook an early warning.
- Without `CLAUDE_CODE_ENABLE_TODO_TOOLS`, teammates had no task tools and
  never marked tasks complete.
- The owner's active time could not be measured: `token-report.py
  --parallel` now measures it.

## Actions

| # | Action | Status | Where |
|---|---|---|---|
| 1 | `/parallel`, the done gate, the templates, the coach | done | [spec](../../superpowers/specs/2026-12-04-parallel-mode-design.md), ADR 0065 |
| 2 | Coordinating sessions rule, lite included | done | ADR 0066 |
| 3 | Measure the first real run (row 7) | open | follow-up ledger |
