# Gate: Parallel mode, many goals: `/parallel` names each run's worktrees, branches and teammates after its goal

- **Spec:** docs/superpowers/specs/2026-12-05-parallel-many-goals-design.md
- **Spec SHA-256:** b34c7f3182604aa0bd2a65852dce8a61f63bdb0a051aeeea155499f31a674f7a
- **Verdict:** pass
- **Date:** 2026-12-06
- **Rounds:** 3 discovery + 1 verification (rerun; the first run's 3 discovery + 2 verification ended `fail` on one unverified fix)

## Key decisions

- Every run-specific name carries the goal name (worktrees `goal-<name>` and `<name>-<lane>`, branches `lane/<name>/<lane>`, teammates `<name>-<lane>`, one gate log per goal), rather than a separate clone per goal
- One coordinator session per goal (Agent Teams: one team per session); several goals run at once in one checkout
- A goal worktree is identified by its checked-out `goal/<name>` branch; the legacy `.worktrees/goal` by folder name alone
- Legacy runs resume in the legacy layout and are not migrated; a branch-only run's layout is read from its own `LANES.md` (or its archived one)
- The hook takes the goal from `teammate_name` split at its last `-`, not the deprecated `team_name`; `gate()` and `CHECK_TIMEOUT` keep their interface
- An unknown teammate during a live run still exits 2, logged with `"goal": null` (legacy lines `""`); step 8 reads those lines
- Step 2's "a run is in progress" stop becomes step 3's per-goal stop "a run of this goal is in progress: `/parallel continue <name>`"; other live goals get a one-line shared CPU, memory and test-database warning (isolation out of scope)
- `continue [<name>]`: resumes the only run, lists several, stops on an unknown name or an ambiguous legacy owner
- `lane-worker.md` is copied when missing (start and continue) and removed at release only when no other run remains
- `LANES.md` "Common rules" has no path; each lane section has a `Worktree:` line; `RUN-LOG.md` gains `## Sessions`
- Step 12's cost is the sum of the run's `Session:` rows, plus earlier overlapping sessions (not claimed by another run) for a legacy run; step 12 only reports it
- No eval; new frozen hook and text tests; the parallel-mode spec's frozen tests untouched and still run; `test_task_gate_edges.py` newly frozen
- Two concurrent teams in one checkout are checked live after merge (row 4); fallback is a separate clone
- ADR 0068 amends ADR 0065; `lite/` gets only the version bump

## Findings fixed

First run:

- round 1 [blocking] Goal named `goal-*` makes its lanes look like goal worktrees: goal worktrees identified by branch; row 1 cases
- round 1 [blocking] Legacy branch-only resume moved to the new layout: legacy re-add rule; ambiguity stop
- round 1 [blocking] The in-progress stop is in step 2: Purpose, Scope, Design corrected
- round 1 [blocking] Step 12 not in Scope: added to Scope and row 2
- round 1 [minor] README hooks row and docstring stale; `test_task_gate_edges.py` unfrozen: Scope and Frozen updated
- round 2 [blocking] HEAD check on legacy folder breaks frozen tests: legacy folder-only check
- round 2 [blocking] Release strands a paused run without `lane-worker.md`: kept while any run remains; continue copies it back
- round 2 [minor] Row 1 "No goal" case, ADR fallback, Purpose wording: fixed
- round 3 [blocking] Step 12 cost used one session's row: `Session:` rows, summed
- round 3 [minor] Local lane branches; step 6 "never `goal`" dropped
- verify 1 [blocking] Session rows under Incidents: new `## Sessions` section
- verify 1 [minor] Release-stage continue row goes to the archived `RUN-LOG.md`
- verify 2 [blocking] Step 12 wrote into the archived table after the branch is gone: step 12 only reports

Rerun:

- round 1 [blocking] Version bump forces a `lite/` change: `lite/` rebuild in Scope In; Out reworded
- round 1 [blocking] Step 10 could re-add a goal-scoped run as legacy: layout read from the run's own `LANES.md`; "cannot tell" narrowed
- round 1 [blocking] Legacy run cost under-reported: legacy runs also sum earlier overlapping sessions
- round 1 [minor] Frozen bullet lists the parallel-mode spec's frozen tests too; `Worktree:` line per lane
- round 2 [blocking] Stops list missed the several-runs stop: added
- round 2 [blocking] Starting a goal whose run is live: per-goal stop in step 3
- round 2 [minor] Archived `LANES.md` read for release-phase legacy runs; legacy cost excludes other runs' sessions; step 8 reads unclaimed lines; Decisions reworded without conversation context
- round 3 [blocking] Row 2 stated the legacy re-add rule two ways: row 2 aligned with Design
- round 3 [minor] Unclaimed lines `"goal": null`; frozen evals "stay untouched"

## Plan questions

- Does the hook resolve a relative `gitdir:` against the worktree folder, treat a detached, missing or unreadable `HEAD` as "not a goal worktree", and accept only a split name equal to a goal it found (never building a path from an unchecked name)? (Run names; The done gate)
- Do the goal-scoped test fixtures use real `git worktree add` or fake `.git` files and gitdir `HEAD` files? (Success criteria, row 1)
- At step 7, when `<lane worktree>` or `<lane branch>` already exists and is not this run's (another goal took the path after step 3), stop with a named message or pick another lane letter? (The command, step 7)
- Should step 11 shut down teammates before the archive commit, so a late `TaskCompleted` from a released run's teammate does not fall to rules 4 or 5? (The done gate)
- Where does step 12 read the run's `Session:` ids after clean-up (the archived `RUN-LOG.md` on `origin/main`)? Is a release-time Session row pushed on its own, and does it re-fire step 8b? (The command, steps 11-12)
- What does the coordinator write when `${CLAUDE_SESSION_ID}` arrives literal or empty? (Session rows)
- Does step 3's live-run stop also match live runs named `<base>-<n>`? (The command, step 3)

## Open

- none
