# One `/parallel` on lean `/ship`: children ship their own specs

- **Status:** approved
- **Date:** 2026-12-13

## Purpose

`/ship` became the lean flow in v3.0.0 (ADR 0071), but everything that runs
several pieces of work at once still assumes the old one:

- `/parallel` gates the spec and the plan, runs Agent Teams lanes, merges
  them into a goal branch and releases it through `/ship --full` steps 5 to
  11 (`references/ship-full.md`, `references/ship-finish.md`). Agent Teams
  never start headless, so the harness bench could not measure it.
- `/ship-many` puts every spec through `agent-kit:spec-gate` first, and its
  runner (`scripts/ship-child.py`) decides on a resume from a handoff file
  that lean `/ship` never writes.
- Lean `/ship` cannot resume: a second run on the same spec fails at
  `git worktree add` because `feat/<slug>` exists. So the runner's one
  resume and any coordinator retry fail.
- The coordinator playbook (`references/coordinating.md`) forbids children
  from running `/ship` and merges them into an integration branch that the
  user merges by hand.

The user wants, in their words, "everything around ship working so that we
are shipping quickly and with good quality", built on the newer `/ship`.
The user also wants sub-sessions that "ship the tasks themselves", with
coordination between sessions fixed. They decided (2026-12-13):

- build on the kit's lean `/ship` v3, with `/ship --full` opt-in only;
- each child runs `/ship` on its own spec, to its own squash-merge on `main`;
- one `/parallel` entry point; `/ship-many` becomes a thin alias; Agent Teams
  lanes are retired.

## Scope

**In:**

- `plugin/commands/ship.md`: resumable (an existing `feat/<slug>` worktree
  or branch is continued, not recreated); catch up with `origin/main` before
  the merge; on a stop, write a stop marker file; child mode (a coordinator
  line in the prompt).
- `plugin/commands/parallel.md`: rewritten as the one coordinator (design
  below).
- `plugin/commands/ship-many.md`: an alias of `/parallel <specs...>`
  restricted to headless children.
- `plugin/references/coordinating.md`: rewritten for children that ship.
- `plugin/scripts/ship-child.py`: the resume decision reads lean `/ship`'s
  stop marker; it states the time limit to the child (backlog entry 11); the
  resume reruns `/agent-kit:ship` from the main checkout, which now
  continues the existing worktree.
- `plugin/scripts/parallel-plan.py` `specs`: a spec header line
  `- **Depends on:** <spec file names>` puts the spec in a later wave than
  each named spec given earlier in the arguments; naming a spec given later
  is an error (exit 1).
- `plugin/rules.md`: the "Parallel mode" and "Coordinating sessions"
  sections.
- Removed with the Agent Teams lanes: `plugin/templates/agents/lane-worker.md`,
  `plugin/templates/coordination/`, `plugin/references/parallel-runs.md`,
  `plugin/references/parallel-questions.md`, `plugin/hooks/task_gate.py`
  and its `TaskCompleted` entry in `plugin/hooks/hooks.json`,
  `plugin/scripts/integrate.py`, `plugin/evals/parallel-routing/`,
  `plugin/evals/parallel-coach/`, `plugin/evals/coordinator-brief/`, and the
  tests that pin only them.
- `knowledge/decisions/0073-parallel-on-lean-ship.md` (supersedes the lane
  parts of ADRs 0065, 0068 and 0070, and the integration branch of 0069),
  its index row.
- `plugin/README.md`, `plugin/references/agent-tools.md`,
  `plugin/.claude-plugin/plugin.json` (description, version 3.1.0),
  `docs/next-steps/backlog.md` (entries 4, 8, 11), `lite/` rebuilt.
- Tests: `tests/test_parallel_lean.py` (new), `tests/test_ship_child.py`,
  `tests/test_ship_many_command.py`, `tests/test_ship_command.py` (lean
  tests), and tests that list kit files.

**Out:**

- `/ship --full`, `/ship-fast` and the `parallel-tasks` skill (reused as
  they are).
- Resuming a child's own session with `claude -p --resume` (backlog entry
  12) and the effort sweep (entry 13).
- `token-report.py --parallel` stays; it still reads past runs.

## Design

### Lean `/ship` changes

1. **Worktree, resumable.** If a worktree on `feat/<slug>` exists, work
   there. Else, if `feat/<slug>` exists locally or on `origin`, add a
   worktree on it. Else create it from `origin/main` as today. On a
   resumed branch, read `git log origin/main..HEAD` and the spec, then
   carry on from the first task the commits do not cover. If a PR is
   already open for the branch, go to the CI step. If it is merged, go
   straight to verify and clean up.
2. **Catch up before the merge.** Other `/ship` runs may merge first. Just
   before `gh pr merge`, `git fetch origin`. If `origin/main` is not an
   ancestor of `HEAD`, `git merge origin/main` (never rebase), run the
   suite, push, and wait for CI again. A conflict counts as a red test
   (3 fix attempts). This catches semantic conflicts between siblings
   before they reach `main`.
3. **Stop marker.** On a stop, write `.claude/ship-stop/<slug>.md` in the
   main checkout (excluded from git through `.git/info/exclude`): the
   reason, what was tried, the branch and the PR if any. Delete it when a
   later run merges. The reply still starts `Stopped: <reason>`.
4. **Child mode.** When the prompt carries a line `Coordinator: <id>`, the
   run is a child: it never asks anyone. Its final message is the report
   (`Done: ...` or `Stopped: ...`), and the app delivers that to the
   coordinator. Lean `/ship` asks nothing anyway, so the only change is
   that report format, plus Remote Control left as the coordinator set it.

### `/parallel`

Arguments: one or more spec paths, or goal text, and optionally
`--headless`, `--max N` (default 3) and `--dry-run`.

1. **Pre-flight.** Run in the main checkout. `git fetch origin`. Resolve and
   validate the specs, with the same exclusions as today's `/ship-many`
   step 1.
2. **Specs from a goal.** For goal text, split the goal into specs that each
   ship on their own, each with a `## Scope` list of the paths it touches.
   Use `superpowers:brainstorming`, asking the user only the decisions the
   design needs. Write them as `docs/superpowers/specs/<today>-<slug>-design.md`.
   Then ask once for approval of the split: one line per spec (title, files,
   wave). Given spec paths are approved by the invocation: no gate, no ask.
3. **Waves.** `parallel-plan.py specs <specs> --max N`. Overlapping specs go
   in later waves. A spec header line `- **Depends on:** <spec file names>`
   puts it in a later wave than those specs; the coordinator lists specs
   so that each comes after the ones it depends on. `--dry-run`
   prints the waves and the launch commands, then stops.
4. **Launch.** The coordinator never commits to `main`. A spec that is not
   on `origin/main` stays in the main checkout, and each child's `/ship`
   copies its own spec into its branch, as it does today. The child prompt
   is `/agent-kit:ship <spec>`, or `/agent-kit:ship --full <spec>` when the
   spec's header has `- **Ship:** full`. Per wave:
   - **App sessions** (the default when `start_session` is available and
     `--headless` is not given): one session per spec, prompt
     `/agent-kit:ship <spec>` plus the child footer from `coordinating.md`.
     The coordinator turns Remote Control off for each child where the
     agent can. Children inherit the coordinator's permission mode, or
     `auto` when the coordinator's mode is `auto` or `bypassPermissions`.
   - **Headless:** one background `ship-child.py` per spec, as `/ship-many`
     does today.
   The next wave starts when every child of the current wave has ended
   (merged or stopped). A stopped child's dependents are skipped and
   reported. Children of one wave never wait on each other.
5. **Coordinate.** Follow `coordinating.md`: stay idle; on each wake, list
   the linked sessions, update the status table, and put the Needs-you
   briefs first.
6. **Finish.** After the last wave: `git fetch origin`, run the suite on a
   detached temporary worktree of `origin/main`, fast-forward local `main`,
   archive each merged child (app mode) after verifying its clean-up, and
   list leftovers. Report one table: spec, wave, status, PR, merge commit,
   cost (headless) and log, then the stopped specs with their stop markers.

### `/ship-many`

`/ship-many <spec.md> ...` runs `/parallel --headless <specs...>` with its
`--max` and `--dry-run` flags. It is kept for scripts and the CLI.

### Coordinator playbook

- **Child brief footer:** the `Coordinator: <id>` line. The child runs
  `/ship`, never asks the user, takes the reversible answer and lists it
  under Questions in its PR. It ends every turn with its report line
  (`Status: working|needs-user|blocked|done - ...`). `done` means merged
  on `main` and cleaned up. A needs-user report carries Question, Options
  and Recommend, and the child ends its turn.
- Status table, Needs-you briefs and Staying reachable stay as they are.
- **Done, archive and verify:** a child is done when its PR is `MERGED`
  (`gh pr view <branch> --json state`), its worktree is gone and its branch
  is deleted locally and on `origin`. Then archive it. When a child stopped,
  leave its worktree and branch, and list them in the report.
- The Integration branch and Release sections are removed: `main` takes
  each child's squash-merge.
- **Children of children:** a child that needs to split its work starts
  its own children the same way, and reports done once they have all
  merged.

### Runner (`ship-child.py`)

- Append to the child's system prompt
  (`--append-system-prompt`): `This /ship run is killed after <timeout>
  minutes; if you cannot merge by then, stop as /ship's stop rules say so
  the stop marker records where you are.`
- **Resume decision**, in order:
  - `merged` when the PR merged;
  - `stop rule` when `.claude/ship-stop/<slug>.md` exists in the main
    checkout and was modified after the attempt started;
  - `timed out` when the attempt timed out;
  - `gh failed`;
  - otherwise `resumed`, rerun from the main checkout.

  The handoff-file check is removed.

## Decisions

- **Children ship to `main` (chosen by the user)** over one integration PR.
  Each piece reaches `main` as soon as it passes CI and review, a stop
  holds back only its own dependents, and step 2 of the lean `/ship`
  changes catches sibling conflicts before the merge.
- **App sessions by default, headless as a flag.** The user sees and can
  steer app sessions. Headless runs (CLI, scripts) keep the measured
  runner.
- **No spec gate in `/parallel` for given specs.** Lean `/ship` dropped the
  gate on bench evidence (ADR 0071); `/ship --full <spec>` remains for a
  risky spec, and a coordinator may start a child with `--full` when the
  spec header says `Ship: full`.
- **Retire Agent Teams lanes.** They need two experimental switches, never
  run headless, and duplicate what per-spec children do with less
  machinery. `token-report.py --parallel` keeps reading old runs.
- **The stop marker lives in the main checkout**, not the worktree, so that
  it survives the worktree's removal and the runner finds it without git.

## Success criteria

| # | Criterion | Check | Command | Pass | When |
|---|---|---|---|---|---|
| 1 | `ship-child.py`: a stop marker written during the attempt gives `resume: stop rule` and no second attempt; no marker, no merge and no timeout gives `resumed` with the rerun in the main checkout; the child command carries `--append-system-prompt` with the limit in minutes | test | `pytest tests/test_ship_child.py` | exit 0 | before merge |
| 2 | Lean `ship.md` states the resume order, the catch-up before merge, the stop marker path and child mode | test | `pytest tests/test_ship_command.py tests/test_parallel_lean.py` | exit 0 | before merge |
| 3 | `parallel.md` has no Agent Teams switch, lane, goal-branch or `ship-full` reference; it launches `/agent-kit:ship` children in app and headless modes; `ship-many.md` defers to it | test | `pytest tests/test_parallel_lean.py tests/test_ship_many_command.py` | exit 0 | before merge |
| 4 | No tracked file outside the archive, ADRs, specs, plans, gates, follow-ups, learning notes and `token-report.py` names `lane-worker`, `LANES.md`, `integrate.py` or `task_gate` | test | `pytest tests/test_parallel_lean.py` | exit 0 | before merge |
| 5 | Full suite and lint green | test | `pytest -n auto -o addopts="" -q` and `ruff check plugin tests scripts` | exit 0 | before merge |
| 6 | Pilot: `/parallel --headless` on two file-disjoint specs in a throwaway repo merges both PRs, each child's run is one attempt, and `main` is green after | manual | run in a scratch repo | both merged | before merge |
