# Parallel runs: session rows, finding a run, a run's cost, checks-first items, machine guards

Read by `/parallel` at steps 3, 6, 7, 8, 10, 11 and 12. `<goal>`, `<lane worktree>`,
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

Pass the run's window as `--from` and `--to`; the run's `Session:` ids still
pick the rows. The window comes from the release pull request, which keeps
the goal branch's commits after step 11's clean-up deletes `goal/<name>`:
`gh pr view <n> --json commits,mergedAt`. `<start>` is the `committedDate`
of the commit whose `messageHeadline` is `coordinator: start goal/<name>`;
`<merged>` is `mergedAt`. When that commit is not in the list (it may be
capped), run `git fetch origin pull/<n>/head` and read it from
`git log --format="%cI %s" FETCH_HEAD`. A run with no merged release pull
request (unmerged or abandoned) ends at its goal branch's last commit,
`git log -1 --format=%cI goal/<name>`, and takes `<start>` from
`git log --format="%cI %s" origin/main..goal/<name>`. When `<start>` is
still not found, leave out `--from` and say so in one line.

A legacy run (its `## Sessions` section was added at a `continue`) also sums
the repo's `/parallel` sessions whose span starts before its first
`Session:` row and overlaps the run's span (its `RUN-LOG.md`'s first row to
its last), leaving out any id listed as a `Session:` row of another run's
`RUN-LOG.md`, live (in a goal worktree or on a `goal/*` branch) or archived
on `origin/main`; step 12 says so in one line.

That sum, not the results table filled at step 11, is the run's cost. Step
12 only reports it, says in its message when it differs from the archived
table, and writes nothing (the goal branch is merged and gone).

## Checks-first items

Read at steps 6, 7, 8 and 11.

- **Marking (step 6).** An item that only writes checks (the plan's
  checks-first task, or its part in that lane) is written in `LANES.md`
  Items as `<item>: <title> (checks first) - done when <check>.`, with one
  line under it per check file it adds:
  `- <check file> until <item>[, <item>...]`, naming every item, in any
  lane, that must merge before that file passes.
- **Task subject (step 7).** Its task's subject is the item line up to
  ` - done when`, so it ends with `(checks first)`.
- **Expected red (step 8).** When a checks-first item merges, copy its
  `- <check file> until ...` lines, unindented (each starts with `- ` at
  the start of the line; the Items list indents them), under `LANES.md`'s `## Expected red` and
  commit. Lines under that heading that start with `- ` at column 0, up
  to the next `## `, are its entries; nothing else is.
- **Merge (step 8).** After each merge, when every `## Checks` failure is
  in a file listed under `## Expected red`, the Merges row's Checks after
  reads `expected red: <check file>, ...` (the failing files); other merges
  go on, and the other lanes are told to sync as after a green merge. Any
  other failure is red. Once every item a line names has merged, a failure
  in that file is red: send it back to the lane of the last named item and
  append ` (due)` to that file's line. Remove a file's line, and commit, at
  the first merge after which every item it names has merged and that file
  passes. A failure in a file whose line was removed is red.
- **Release (step 11).** The release starts only with `## Expected red`
  empty; a remaining entry is red and goes back to the lane of its last
  named item.
- **The done gate** (`task_gate.py`) exits 0 whatever the checks return
  for a task whose subject ends with `(checks first)`, and for every task
  while `## Expected red` has an entry, and still logs; the merge-time
  check stays the gate.

## Machine guards

Read at steps 3, 6, 8, 10 and 11.

- **Keep awake (step 3, each step 8 merge and each `/parallel continue`).** Where the agent
  has a keep-awake tool (the Claude desktop app's `request_keep_awake`),
  request it with `until: "session_idle"` for the run; the app releases it
  after about 5 idle minutes or 12 hours, or when the session stops, so
  never release it yourself and request it again at each merge.
  Otherwise say in one line that a machine that sleeps stalls the lanes.
- **Needs Docker (step 6).** When the repo's checks need Docker (a
  `## Checks` command or the repo's test setup runs `docker` or
  `docker compose`), write `Needs Docker: yes` on the line after the
  `## Checks` block.
- **Docker (steps 8, 10 and 11).** In a run marked `Needs Docker: yes`,
  run `docker info` before each of your own checks runs. If it fails,
  start Docker the platform's way (Windows:
  `Start-Process "$env:ProgramFiles\Docker\Docker\Docker Desktop.exe"`;
  macOS: `open -a Docker`; Linux: `systemctl --user start docker-desktop`),
  wait up to 3 minutes for `docker info` to answer, and add an Incidents
  row. If Docker still does not answer, merge nothing more and ask the
  owner in the "Waiting on you" block.
- **Hold checks (steps 8 and 10).** Before each of your own checks runs,
  message every running lane `hold checks` and wait for each `held` reply,
  up to 10 minutes; name a lane that has not replied by then in an
  Incidents row and go on. Send `resume` when your checks are done. Lanes
  still run their own checks at the same time as each other.
