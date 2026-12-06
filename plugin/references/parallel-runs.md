# Parallel runs: session rows, finding a run, a run's cost

Read by `/parallel` at steps 3, 10 and 12. `<goal>`, `<lane worktree>`,
`<lane branch>`, `<session id>` and "goal worktree" are as the command's
Run names section defines them.

## Session rows

At step 3 and at each `/parallel continue`, add
`- <time> Session: <session id>` to the `## Sessions` section of the run's
`RUN-LOG.md`; after step 11's archive commit, to the archived `RUN-LOG.md`.
A legacy run's `RUN-LOG.md` without that section gets it, after
`## Incidents`. When `<session id>` is empty or unexpanded (the command's Run
names), use the `id` of the newest row of `token-report.py --parallel`
(this session); with no row, write `Session: unknown` and add an Incidents
row saying this session's cost is missing from the report. Commit the row
with the step's next commit; never push it on its own.

## Finding a run

`/parallel continue [<name>] [checks: ...]`: a token after `continue` that
does not start with `checks:` is the name.

The runs are each goal worktree (the legacy `.worktrees/goal`'s name is its
branch's `<name>`) plus each local `goal/<name>` branch checked out in no
worktree, a **branch-only run**.

- A branch-only run is legacy when the "Common rules" of its `LANES.md`,
  read with `git show goal/<name>:docs/coordination/LANES.md`, still hold
  the old template's literal `.worktrees/<lane>` and no local
  `lane/<name>/*` branch exists; otherwise it is goal-scoped. When that
  branch has no `docs/coordination/LANES.md` (a run past step 11's archive
  commit), apply the same test to the newest
  `docs/coordination/archive/*-<name>/LANES.md` on it; a branch with
  neither is goal-scoped.
- Re-add a legacy branch-only run with
  `git worktree add <repo-root>/.worktrees/goal goal/<name>` (its
  `lane/<lane>` branches keep its lane work) and a goal-scoped one with
  `git worktree add <repo-root>/.worktrees/goal-<name> goal/<name>`.
- When two or more branch-only runs read as legacy, or one does while
  `.worktrees/goal` exists, stop with "cannot tell which run owns
  `lane/a`..." and list the runs: only one legacy run can own them.
- With a name: resume the run of that name, re-added as above if
  branch-only; with no such run, stop with "no run named `<name>`" and
  list the runs.
- Without a name: with exactly one run, resume it, re-added as above if
  branch-only; with several, list each as `/parallel continue <name>` and
  stop; with none, stop with "no run in progress".

## A run's cost

The run's sessions are the ids of its `Session:` rows, read after
`git fetch origin` from
`git show origin/main:docs/coordination/archive/<date>-<name>/RUN-LOG.md`,
plus `<session id>` when this session's row did not reach `origin/main`.
Owner replies, owner active minutes and cost are the sums of the
`token-report.py --parallel` rows whose `id` is one of them, not the sum of
all rows. A `Session: unknown` row is named in one line as missing.

A legacy run (its `## Sessions` section was added at a `continue`) also sums
the repo's `/parallel` sessions whose span starts before its first
`Session:` row and overlaps the run's span (its `RUN-LOG.md`'s first row to
its last), leaving out any id listed as a `Session:` row of another run's
`RUN-LOG.md`, live (in a goal worktree or on a `goal/*` branch) or archived
on `origin/main`; step 12 says so in one line.

That sum, not the results table filled at step 11, is the run's cost. Step
12 only reports it, says in its message when it differs from the archived
table, and writes nothing (the goal branch is merged and gone).
