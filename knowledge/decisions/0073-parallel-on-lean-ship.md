# ADR 0073: `/parallel` coordinates child `/ship` sessions that each merge their own spec

- **Status:** accepted; amended by 0074
- **Date:** 2026-12-13

## Context

`/ship` became the lean flow in v3.0.0
([ADR 0071](0071-lean-ship-default.md)), but the commands that run several
pieces of work at once still assumed the old one. `/parallel` gated the
spec and the plan, ran Agent Teams lanes, merged them into a goal branch and
released it through `/ship --full`'s steps; Agent Teams never start
headless, so the harness bench could not measure it. `/ship-many` gated
every spec first, and its runner decided on a resume from a handoff file
that lean `/ship` never writes. Lean `/ship` could not resume: a second run
on the same spec failed at `git worktree add`. The coordinator playbook
forbade children from running `/ship` and merged them into an integration
branch the user merged by hand. The design is in
[the parallel on lean ship spec](../../docs/superpowers/specs/2026-12-13-parallel-on-lean-ship-design.md).

## Decision

- **Children ship to `main` (chosen by the user)**, over one integration
  PR. Each child runs `/ship` on its own spec, to its own squash-merge.
  Each piece reaches `main` once it passes CI and review, and a stop holds
  back only its own dependents. Before its merge, `/ship` merges
  `origin/main` into the branch and reruns the suite and CI when `main`
  moved, which catches conflicts between siblings.
- **One entry point.** `/parallel <goal text | spec.md ...>` plans waves of
  file-disjoint specs (`parallel-plan.py specs`, which also honours a spec
  header line `- **Depends on:** <spec file>`) and starts one child per
  spec. Goal text is split into specs with one approval of the split.
  `/ship-many` is an alias for `/parallel --headless`.
- **App sessions by default, headless as a flag.** The user sees and can
  steer app sessions; headless runs (`ship-child.py`, for the CLI and
  scripts) keep the measured runner.
- **No spec gate for given specs.** Lean `/ship` dropped the gate on bench
  evidence; `/ship --full` remains for a risky spec, and a child starts
  with `--full` when its spec header says `- **Ship:** full`.
- **Lean `/ship` is resumable.** It continues an existing `feat/<slug>`
  worktree or branch and goes straight to verify when the PR already
  merged, so rerunning the same `/parallel` continues a batch.
- **The stop marker lives in the main checkout**
  (`.claude/ship-stop/<slug>.md`), not the worktree, so it survives the
  worktree's removal and the runner finds it without git. The runner's
  resume decision reads it in place of the handoff file: merged, stop
  marker written during the attempt, timed out, `gh` failed, else resumed.
- **Retire Agent Teams lanes.** They need two experimental switches, never
  run headless, and duplicate what per-spec children do with less
  machinery. Removed: the lane-worker role, the coordination templates,
  the `TaskCompleted` done gate, `integrate.py`, the parallel-runs and
  parallel-questions references and their evals.
  `token-report.py --parallel` keeps reading past runs.

## Consequences

- Supersedes [ADR 0065](0065-parallel-mode.md) and
  [ADR 0068](0068-parallel-many-goals.md) (Agent Teams lanes and goals).
  Amends [ADR 0069](0069-coordinator-playbook.md) (the integration branch
  and the rule that children never run `/ship` are gone; briefing,
  archiving and staying reachable stay) and
  [ADR 0070](0070-parallel-run-measures.md) (the checks-first done gate
  and `hold checks` are gone; the run window in `token-report.py` stays).
- No goal branch, no lanes, no `/parallel continue` and no environment
  switches. A coordinator never commits to `main`.
- Sibling specs that touch the same file run in later waves; a semantic
  conflict missed by the file check surfaces as a red suite at the
  catch-up merge and counts as a failing test.
- Checked by `tests/test_parallel_lean.py`, `tests/test_ship_child.py`,
  `tests/test_ship_many_command.py` and `tests/test_ship_command.py`; a
  pilot on two file-disjoint specs runs before the merge.
