# Parallel mode, many goals: `/parallel` names each run's worktrees, branches and teammates after its goal

- **Status:** approved
- **Date:** 2026-12-05
- **Frozen:** `tests/test_task_gate_goals.py`, `tests/test_parallel_many_goals.py`, `tests/test_task_gate_edges.py`, `tests/test_task_gate.py`, `tests/test_parallel_templates.py`

## Purpose

`/parallel` (ADR 0065, spec `docs/superpowers/specs/2026-12-04-parallel-mode-design.md`)
runs one goal per repository. A second goal in the same checkout cannot start
or would collide, because every name the run uses is fixed:

- The goal worktree is always `<repo-root>/.worktrees/goal`. Step 2
  (Pre-flight) stops with "a run is in progress" whenever it exists and the argument is
  not `continue`, and `/parallel continue` re-adds
  it only from "the one local `goal/*` branch".
- Every run's lanes are `a`, `b`, `c`: worktrees `.worktrees/a`..., branches
  `lane/a`..., teammates named `a`....
- The done gate (`plugin/hooks/task_gate.py`) reads its checks only from
  `.worktrees/goal/docs/coordination/LANES.md`, finds the lane worktree as
  `.worktrees/<teammate_name>`, and appends every result to one log,
  `.claude/gate-log/task-completed.jsonl`.
- The release's clean-up deletes `<repo-root>/.claude/agents/lane-worker.md`,
  which another live run still needs to respawn its lanes.

This is a limit of how the command is written, not of Claude Code: the Agent
Teams docs (https://code.claude.com/docs/en/agent-teams.md, "Limitations")
allow one team per session, and store each team under a session-derived name
(`~/.claude/teams/session-<8 chars>/`), so two coordinator sessions have two
separate teams. This spec makes every run-specific name carry the goal name,
so two or more goals run at once in one checkout, each from its own
coordinator session, and runs started under the old layout still resume.

## Scope

**In:**

- `plugin/commands/parallel.md`: a "Run names" block, goal-scoped names in
  the preamble's `<goal>` and `git -C` paths and in steps 2, 3, 6, 7, 8, 10,
  11 and 12, `continue [<name>]` in the argument hint and step 10, the Stops
  list, and the clean-up rule for `lane-worker.md` (Design, The command).
- `plugin/hooks/task_gate.py` and its module docstring: find the goal a
  finished task belongs to, and one gate log per goal (Design, The done
  gate).
- `plugin/templates/coordination/LANES.md`: "Common rules" drops its
  worktree path and each lane section gains a `Worktree:` line (Design,
  Templates).
- `plugin/templates/coordination/RUN-LOG.md`: a `## Sessions` section
  (Design, Templates).
- `tests/test_task_gate_goals.py` (new) and `tests/test_parallel_many_goals.py`
  (new): the checks of rows 1 and 2.
- `knowledge/decisions/0068-parallel-many-goals.md` (new) and its row in
  `knowledge/decisions/README.md` (Design, ADR).
- `docs/superpowers/followups/2026-12-04-parallel-mode-7.md`: one sentence
  that the measured run must not overlap another goal's run (Design, Measuring).
- `plugin/README.md`: the `/parallel` paragraph mentions `continue [<name>]`,
  several goals per repository and the goal-scoped worktree and branch names;
  the `task_gate.py` row of the hooks table names the goal lookup and the
  per-goal log.
- `plugin/.claude-plugin/plugin.json`: the next minor version.
- `lite/`: rerun `python scripts/build-lite.py` and commit the result (the
  version change only; `build-lite.py` copies the version into
  `lite/.claude-plugin/plugin.json`).

**Out:**

- CPU, memory and test-database sharing between concurrent runs. Two runs
  each running the full checks share the machine, and a repo whose tests use
  a fixed database name may need one database per goal; renaming does not fix
  either. The coordinator only warns in one line (Design, The command).
- `/parallel` content in `lite/`: the command, its templates and the hook
  stay excluded from agent-kit-lite (`EXCLUDED_COMMANDS`); only the version
  change reaches `lite/` (Scope In).
- A per-goal filter in `token-report.py --parallel`: it already prints one row
  per coordinator session with its session id, and the run's `RUN-LOG.md`
  names its own sessions (Design, Measuring).
- More than one goal per coordinator session (Agent Teams allows one team per
  session).
- Changes to the frozen files of the parallel-mode spec
  (`tests/test_task_gate.py`, `tests/test_parallel_templates.py`, the
  `parallel-routing` and `parallel-coach` evals): they stay untouched, and the two test files keep
  passing (row 3), which is how the old layout is shown to still work.

## Design

### Run names

A run's **layout** follows from its goal worktree's folder:

| | Goal-scoped run (new) | Legacy run |
|---|---|---|
| Goal worktree | `<repo-root>/.worktrees/goal-<name>` | `<repo-root>/.worktrees/goal` |
| Goal branch | `goal/<name>` | `goal/<name>` |
| Lane worktree | `<repo-root>/.worktrees/<name>-<lane>` | `<repo-root>/.worktrees/<lane>` |
| Lane branch | `lane/<name>/<lane>` | `lane/<lane>` |
| Teammate name | `<name>-<lane>` | `<lane>` |
| Gate log | `<repo-root>/.claude/gate-log/task-completed-<name>.jsonl` | `<repo-root>/.claude/gate-log/task-completed.jsonl` |

A **goal worktree** is a worktree at `.worktrees/goal-<name>` whose checked-out
branch is `goal/<name>`, or the legacy `.worktrees/goal` (known by its folder
name alone, with no branch check, as today). A folder matching `goal-*` on any other branch (a lane of a
goal named `goal-tracker` is `.worktrees/goal-tracker-a` on
`lane/goal-tracker/a`; a `/ship` feature worktree may be `.worktrees/goal-x`
on `feat/goal-x`) is never a goal worktree. The command reads branches from
`git worktree list --porcelain`; the hook reads the worktree's `.git` file to
its gitdir and that gitdir's `HEAD` (`ref: refs/heads/goal/<name>`), with no
subprocess.

`<lane>` is still `a`, `b` or `c`. Every new run uses the goal-scoped layout;
a legacy run (one started before this change) keeps the legacy layout until
it is released. `parallel.md` states this table once, near the top, and every
later step uses the names `<goal>`, `<lane worktree>`, `<lane branch>`,
`<teammate>` and `<gate log>` from it instead of literal paths.

### The command

- **Step 2 (pre-flight).** Remove the "a run is in progress" stop.
- **Step 3 (goal branch).** When the base `<name>` (before any `-2`) is a
  live run (a goal worktree or a branch-only run, as step 10 defines them),
  stop with "a run of this goal is in progress: `/parallel continue <name>`",
  as step 2 does today for the single run. Otherwise the name rule gains
  collisions, for leftovers that are not live runs: add `-2`, `-3`, ... while `goal/<name>` exists locally or
  on `origin`, `.worktrees/goal-<name>` exists, any `.worktrees/<name>-<lane>`
  for `a`, `b`, `c` exists, a local branch `lane/<name>` exists (git cannot
  hold both `lane/<name>` and `lane/<name>/a`), or a local branch
  `lane/<name>/<lane>` is left over from an earlier run (lanes are never
  pushed). Run
  `git worktree add <repo-root>/.worktrees/goal-<name> -b goal/<name> origin/main`.
  Copy `lane-worker.md` only when `<repo-root>/.claude/agents/lane-worker.md`
  is missing (it is the same template for every run). When another goal
  worktree exists (as defined in Run names), say in one
  line which goals are live and that their checks share this machine's CPU,
  memory and any fixed test-database name, then go on.
- **Step 6 (lanes).** Lane names stay `a`, `b`, `c`; "never `goal`" is
  dropped, since a lane worktree is now `<name>-<lane>` (legacy runs never
  reach step 6 again: their lanes exist).
- **Step 7 (spawn).** `git worktree add <lane worktree> -b <lane branch> goal/<name>`;
  each teammate is named exactly `<teammate>`; the spawn prompt names the
  absolute `<lane worktree>`.
- **Step 8 (run loop).** The early-warning log is `<gate log>`; the
  coordinator also reads new lines of `task-completed.jsonl` with
  `"goal": null`, where rule 5 logs a teammate no goal claims (a misnamed lane
  of its own would show there). Lane commands
  run as `git -C <lane worktree> ...`.
- **Step 10 (continue).** Arguments: `continue [<name>] [checks: ...]`; a
  token after `continue` that does not start with `checks:` is the name.
  The **runs** are each goal worktree (as defined in Run names; the legacy
  one's name is its branch's `<name>`) plus each local `goal/<name>` branch
  checked out in no worktree (a **branch-only run**).
  - A branch-only run's layout comes from its own goal branch: it is
    **legacy** when that branch's `docs/coordination/LANES.md` "Common rules"
    still holds the old template's literal `.worktrees/<lane>` (new runs'
    "Common rules" have no path; see Templates) and no local
    `lane/<name>/*` branch exists; otherwise goal-scoped. Read the file with
    `git show goal/<name>:docs/coordination/LANES.md`; when
    `docs/coordination/LANES.md` is absent (a run past step 11's archive
    commit), read the newest `docs/coordination/archive/*-<name>/LANES.md` on
    that branch for the same test; a branch with neither is goal-scoped. Re-add a legacy run as `.worktrees/goal` (its
    `lane/<lane>` branches keep its lane work) and a goal-scoped one as
    `.worktrees/goal-<name>`. When two or more branch-only runs read as
    legacy, or one does while `.worktrees/goal` exists, stop with "cannot
    tell which run owns `lane/a`..." and list the runs, since only one
    legacy run can own them.
  - With a name: the run of that name, re-added as above if branch-only; no
    such run: stop with "no run named `<name>`" and list the runs.
  - Without a name: exactly one run: resume it (re-added as above if
    branch-only). Several: list each as `/parallel continue <name>` and stop.
    None: "no run in progress".
  - Before the `lane-worker` agent-type check, copy
    `${CLAUDE_PLUGIN_ROOT}/templates/agents/lane-worker.md` to
    `<repo-root>/.claude/agents/lane-worker.md` when it is missing (another
    run's release may have removed it).
  - The rest of step 10 is unchanged, using the run's layout: re-add a missing
    lane worktree from `<lane branch>` (else from the goal branch) and respawn
    teammates as `<teammate>`.
- **Step 11 (release).** Clean-up removes each `<lane worktree>` and each
  `<lane branch>`, and removes `<repo-root>/.claude/agents/lane-worker.md`
  only when no other run remains: no goal worktree other than this run's
  (as defined in Run names) and no branch-only run (step 10).
- **Session rows.** At step 3 and at each `/parallel continue`, the
  coordinator adds `- <time> Session: <id>` to `RUN-LOG.md` `## Sessions`
  (after step 11's archive commit, to the archived `RUN-LOG.md`), with
  `<id>` the first 8 characters of `${CLAUDE_SESSION_ID}` (the `id` column of
  `token-report.py --parallel`), and commits it with the step's next commit.
- **Step 12 (report).** The cost and owner figures are the sum of the
  `token-report.py --parallel` rows whose `id` is one of this run's
  `Session:` entries, not the sum of all rows (Measuring). A run whose
  `## Sessions` was added at a `continue` (a legacy run) also sums the
  `/parallel` sessions of the repo whose span starts before its first
  `Session:` row and overlaps the run's span (the old one-run-per-repo
  rule, valid because a legacy run was the repo's only run), leaving out any
  session id listed as a `Session:` row of another run's `RUN-LOG.md` (live
  or archived on `origin/main`), and step 12
  says so in one line. That sum, not the
  results table filled at step 11, is the run's cost; step 12 only reports it
  (the goal branch is merged and gone by then) and says in its message when
  it differs from the archived table.
- **Stop list.** "a run is in progress" (step 2) is replaced by "a run of
  this goal is in progress: `/parallel continue <name>`" (step 3); added are
  "no run named `<name>`", "`/parallel continue` with no name finds several
  runs: list each as `/parallel continue <name>`" and "cannot tell which run
  owns `lane/a`..." (all step 10).

### The done gate

`task_gate.py` keeps its contract (exit 2 only during a live run, everything
else exit 0, exit 0 on an unexpected exception) and changes how it finds the
run:

1. A **live goal** is a goal worktree (as defined in Run names: a
   `.worktrees/goal-<name>` checked through its `HEAD`, the legacy
   `.worktrees/goal` by folder alone) whose `docs/coordination/LANES.md` has a `## Checks`
   block with at least one command: each `.worktrees/goal-<name>` on
   `goal/<name>` (goal `<name>`) and the legacy `.worktrees/goal`.
2. No live goal, or no `teammate_name`: exit 0, no log line (as today).
3. A teammate name with no `-` skips this rule. Otherwise it splits at its
   last `-` into `<name>` and `<lane>`. When
   `<lane>` is `a`, `b` or `c` and `goal-<name>` is live, that goal owns the
   task: checks come from its `LANES.md`, run in `.worktrees/<name>-<lane>`,
   and the log line goes to `task-completed-<name>.jsonl`.
4. Otherwise, when the legacy goal is live, the task is the legacy run's and
   the hook behaves exactly as today (worktree `.worktrees/<teammate_name>`,
   teammate `goal` refused, log `task-completed.jsonl`).
5. Otherwise (live goals exist but none matches): print
   `No goal for teammate '<teammate_name>'; live goals: <names>` on stderr,
   exit 2, and log to `task-completed.jsonl` with `"goal": null` (legacy-run
   lines carry `"goal": ""`, so the two are told apart). This keeps today's behaviour for
   an unknown teammate during a run.

A goal-scoped match whose lane worktree is missing prints the existing "No
worktree at ..." message and exits 2, logged in the goal's log. Each log line
gains `"goal": "<name>"` (empty string for the legacy run). Goal names follow
the existing `NAME_RE`; the split uses the last `-`, so goal names may
contain hyphens (`health-metrics-a` → goal `health-metrics`, lane `a`).
`gate(event, project)` keeps its signature and `CHECK_TIMEOUT` stays a module
constant, because `tests/test_task_gate_edges.py` calls and patches them; the
goal lookup goes in new helper functions.

### Templates

`LANES.md` "Common rules" reads
`Work only inside your worktree, the Worktree: path in your lane section, running git as git -C <that path>`,
with no path of its own, and each lane section gains a
`Worktree: <lane worktree>` line that the coordinator fills with the
absolute path at step 6 (it already fills each lane section). The `lane-worker.md` role is unchanged: it already
takes its worktree path and `goal/<name>` from the spawn prompt. Existing
`LANES.md` files of legacy runs are not rewritten.

`RUN-LOG.md` gains, after `## Incidents`, a `## Sessions` section holding
`- <time> Session: <id>`, one line per coordinator session of the run, so
session rows are never counted or reported as incidents. A legacy run's
`RUN-LOG.md` without the section gets it added on its next `continue`.

### Measuring

Row 7 of the parallel-mode spec sums the `/parallel` sessions that overlap a
run's span, assuming one run per repository. The follow-up file gains:
"Measure a run that did not overlap another goal's run in the same repo; with
overlapping runs, sum only the rows whose `id` is one of that run's
`Session:` entries in its archived `RUN-LOG.md`." A run often spans several
coordinator sessions (a restart to load `lane-worker`, a pause), so step 12
sums the rows of all of this run's sessions, identified the same way.

### ADR

ADR 0068 "`/parallel` runs several goals per repository": every run-specific
name carries the goal name; one coordinator session per goal (Agent Teams'
one team per session); the legacy `.worktrees/goal` layout resumes unchanged;
concurrent runs share CPU, memory and test databases, which the kit does not
isolate. It amends ADR 0065 (index: "amended by 0068" on 0065's row, as
narrowed ADRs are marked today). If 0068 is taken on `main` when this ships,
use the next free number in the file, the index, this spec's Scope and row
3's commands.

## Decisions

- **Name everything after the goal (chosen)** over documenting "run a second
  goal from a separate clone": a clone needs its own dependencies and disk
  and is easy to get wrong, and the change is local to one command, one hook
  and one template. (User's pick, 2026-12-05.)
- **No per-goal coordination folder.** An alternative put coordination files in `docs/coordination/<name>/`. Each goal has its own
  branch and worktree, so `docs/coordination/` never collides between runs,
  and the release already archives into `archive/<date>-<name>/`. Only the
  hook needed to read the right worktree. (My call.)
- **Goal from the teammate name, not from `team_name`.** The TaskCompleted
  input's `team_name` is documented as deprecated and session-derived, so it
  cannot name a goal; `teammate_name` is set by the coordinator. (My call,
  from https://code.claude.com/docs/en/hooks.md#taskcompleted.)
- **One log per goal**, plus a `goal` field on each line, so a coordinator
  reads only its own run's early warnings. (My call.)
- **Legacy runs resume in the legacy layout** rather than being migrated: a
  live run in another repo started before this change, and moving its
  worktrees and branches mid-run risks losing lane work. (My call.)
- **Unknown teammate during a live run still exits 2.** This matches today's
  hook (a missing worktree exits 2) and keeps a mis-named lane from passing
  silently. (My call.)
- **New test files instead of editing frozen ones.** The parallel-mode spec
  froze `tests/test_task_gate.py` and `tests/test_parallel_templates.py`;
  they stay as they are and must still pass, which checks the legacy layout.
  (My call.) `tests/test_task_gate_edges.py`, run in row 3 and not frozen
  before, is frozen here: the hook keeps the interface it uses.
- **A goal worktree is known by its branch, not only its folder name.** A
  goal named `goal-tracker` has lane worktrees `.worktrees/goal-tracker-a`,
  and a `/ship` feature may use `.worktrees/goal-x`; matching folders alone
  would count them as goals. Checking the checked-out branch avoids
  forbidding goal names that start with `goal`. The legacy `.worktrees/goal`
  keeps today's folder-only check: its name is unambiguous, and the frozen
  legacy tests build it with no `.git` file. (My call.)
- **No eval: the change is to names and lookup.** The coordinator's
  behaviour (routing, the "Waiting on you" block) is unchanged and covered by
  the existing `parallel-routing` eval; the new lookup logic is checked by
  hook tests, the command text by text tests, and two concurrent teams can
  only be shown live (row 4). (My call.)
- **Concurrent teams in one folder are unverified.** The Agent Teams docs
  do not say whether two sessions in one project directory can each run a
  team at once; row 4 checks it on the first real use. If it fails, the
  fallback is to run the second coordinator from a separate clone, and this
  spec's naming still prevents collisions there. (My call.)

## Success criteria

| # | Criterion | Check | Command | Pass | When |
|---|---|---|---|---|---|
| 1 | With live goals `alpha` and `beta-x` (hyphenated) and lane worktrees `.worktrees/alpha-a` and `.worktrees/beta-x-b`: teammate `alpha-a` runs only `alpha`'s checks, in `.worktrees/alpha-a`, logged in `task-completed-alpha.jsonl` with `"goal": "alpha"`; teammate `beta-x-b` runs only `beta-x`'s checks in its worktree and logs to `task-completed-beta-x.jsonl`; a failing check in one goal does not affect the other; a goal whose `LANES.md` has no commands is not live; with only goal-scoped goals live, teammate `gamma-a` with no `goal-gamma` exits 2 with "No goal for teammate" and logs `"goal": null`; a goal-scoped match with no lane worktree exits 2 with "No worktree at"; with only the legacy `.worktrees/goal` live, teammate `a` behaves as before and logs to `task-completed.jsonl` with `"goal": ""`; with both legacy and goal-scoped runs live, each teammate reaches its own run; a lane worktree `.worktrees/goal-x-a` on branch `lane/goal-x/a` holding a filled `LANES.md` is not a live goal, and teammate `goal-x-a` of live goal `goal-x` reaches it; a `.worktrees/goal-y` on a non-goal branch is not live; no live goal exits 0 with no log | test | `pytest tests/test_task_gate_goals.py` | exit 0 | before merge |
| 2 | `parallel.md` has the run-names table with both layouts; has no "a run is in progress" stop; uses `.worktrees/goal-<name>`, `lane/<name>/<lane>` and `<name>-<lane>`; its argument hint and step 10 accept `continue [<name>]` and list the runs when there are several; step 10 re-adds a branch-only run that reads as legacy as `.worktrees/goal`, and a goal-scoped one as `.worktrees/goal-<name>`; goal worktrees are identified by their `goal/<name>` branch; `RUN-LOG.md` has a `## Sessions` section and stays within its 40-line cap; step 3 and step 10 log a `Session:` row there with the first 8 characters of `${CLAUDE_SESSION_ID}`; step 12 sums the `token-report.py --parallel` rows of this run's `Session:` ids; step 11 removes `lane-worker.md` only when no other run (goal worktree or branch-only run) remains; step 10 copies `lane-worker.md` back when it is missing; step 3 stops with "a run of this goal is in progress" when the base name is a live run; the Stops section lists that stop, "no run named", the several-runs listing and "cannot tell"; step 3 warns about shared CPU, memory and test databases when another goal is live; `LANES.md` "Common rules" names no worktree path and each lane section has a `Worktree:` line; step 10 decides a branch-only run's layout from its own `LANES.md` (old literal `.worktrees/<lane>` and no `lane/<name>/*` branch: legacy) and stops "cannot tell" only when two legacy candidates exist; step 12 also sums the overlapping pre-`Session:` sessions for a legacy run | test | `pytest tests/test_parallel_many_goals.py` | exit 0 | before merge |
| 3 | The parallel-mode spec's frozen tests still pass unchanged; ADR 0068 and its index row exist and 0065's row says "amended by 0068"; the follow-up file carries the overlap sentence; this spec lints clean; the lite build is current; full suite and lint pass | test | `pytest tests/test_task_gate.py tests/test_task_gate_edges.py tests/test_parallel_templates.py`, `ls knowledge/decisions/0068-parallel-many-goals.md`, `grep -c "amended by 0068" knowledge/decisions/README.md`, `grep -c "did not overlap another goal" docs/superpowers/followups/2026-12-04-parallel-mode-7.md`, `python plugin/scripts/spec-lint.py docs/superpowers/specs/2026-12-05-parallel-many-goals-design.md`, `python scripts/build-lite.py --check`, `pytest`, `ruff check plugin tests scripts` and `ruff format --check plugin tests scripts` | all exit 0, each `grep` prints at least `1` | before merge |
| 4 | Two `/parallel` coordinator sessions in one repo, each with its own goal and at least one lane, run at the same time: each lane's finished task is gated by its own goal's checks (its line in its own `task-completed-<name>.jsonl`), neither run touches the other's worktrees or branches, and releasing the first keeps `.claude/agents/lane-worker.md` for the second | manual | each goal's `.claude/gate-log/task-completed-<name>.jsonl`, `git worktree list` and `git branch --list "lane/*"` after the first release | each log holds only its goal's teammates; after the first release the second run's worktrees, branches and `lane-worker.md` remain | after merge: after 1 /parallel run with two goals |
