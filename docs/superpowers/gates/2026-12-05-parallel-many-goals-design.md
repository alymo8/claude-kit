# Gate: Parallel mode, many goals: `/parallel` names each run's worktrees, branches and teammates after its goal

- **Spec:** docs/superpowers/specs/2026-12-05-parallel-many-goals-design.md
- **Spec SHA-256:** 9c584aaf8581c9ad9a4d03fdc047a3af597befb905b1cbc0cb393ccb41f308c3
- **Verdict:** fail
- **Date:** 2026-12-06
- **Rounds:** 3 discovery + 2 verification

## Key decisions

- Every run-specific name carries the goal name (worktrees `goal-<name>` and `<name>-<lane>`, branches `lane/<name>/<lane>`, teammates `<name>-<lane>`, one gate log per goal), rather than a separate clone per goal
- One coordinator session per goal; more than one goal per session is out (Agent Teams: one team per session)
- Legacy runs keep and resume in the old `.worktrees/goal` layout, including a branch-only legacy run when legacy `lane/<lane>` branches exist; they are not migrated
- A goal worktree is identified by its checked-out `goal/<name>` branch; the legacy `.worktrees/goal` by its folder name alone
- No per-goal coordination folder; each goal's `docs/coordination/` lives on its own branch
- The hook finds the goal from `teammate_name` split at its last `-`, not from the deprecated `team_name`; `gate()` and `CHECK_TIMEOUT` keep their interface
- An unknown teammate during a live run still exits 2, logged to the legacy log with `"goal": ""`
- `lane-worker.md` is copied only when missing (also at `continue`) and removed at release only when no other run (goal worktree or branch-only) remains
- Each coordinator session logs a `Session: <id>` row in a new `RUN-LOG.md` `## Sessions` section; step 12 sums the `token-report.py --parallel` rows of those ids and only reports the sum
- Lane-name collisions are checked against local `lane/*` branches; "never `goal`" is dropped for lane names
- CPU, memory and test-database isolation is out of scope; the coordinator warns in one line
- No eval; new frozen hook and text test files, the parallel-mode spec's frozen tests untouched; `tests/test_task_gate_edges.py` newly frozen
- Two concurrent teams in one checkout are unverified until the first real run (row 4); fallback is a separate clone
- ADR 0068 amends ADR 0065

## Findings fixed

- round 1 [blocking] Goal named `goal-*` makes its lanes look like goal worktrees: goal worktrees identified by their `goal/<name>` branch; row 1 cases added
- round 1 [blocking] Legacy branch-only resume moved to the new layout: re-added as `.worktrees/goal` when legacy lane branches exist; ambiguity stop added
- round 1 [blocking] The in-progress stop is in step 2: Purpose, Scope and Design say step 2
- round 1 [blocking] Step 12 not in Scope: added to Scope and row 2
- round 1 [minor] README hooks row stale: Scope covers the paragraph, hooks row and hook docstring
- round 1 [minor] `test_task_gate_edges.py` unfrozen: frozen, with a Decisions line
- round 2 [blocking] HEAD check on legacy folder breaks frozen tests: legacy folder keeps folder-only check; Decisions line
- round 2 [blocking] Release strands a paused run without `lane-worker.md`: kept while any run remains; step 10 copies it back
- round 2 [minor] Row 1 "No goal" case assumed no legacy run: says only goal-scoped goals live
- round 2 [minor] ADR fallback skipped row 3: added
- round 2 [minor] Purpose overstated the step 2 stop: "and the argument is not `continue`"
- round 3 [blocking] Step 12 cost used one session's row: `Session:` rows per coordinator session, step 12 sums them; Measuring and row 2 updated
- round 3 [minor] Lane-ref collision local or remote: local branches
- round 3 [minor] Step 6 "never `goal`": dropped, with reason
- verify 1 [blocking] Session rows under Incidents inflate incidents: new `## Sessions` section in the `RUN-LOG.md` template; Scope and row 2 updated
- verify 1 [minor] Release-stage continue row location: archived `RUN-LOG.md`; step 12's sum is the run's cost
- verify 2 [blocking] Step 12 wrote into the archived table after the branch is gone: step 12 only reports the sum and notes a difference

## Plan questions

- Does the helper resolve a relative `gitdir:` path against the worktree folder, and treat any read or parse failure as "not a goal worktree"? (Run names)
- Do the goal-scoped test fixtures use real `git worktree add` or fake `.git` files and gitdir `HEAD` files? (Success criteria, row 1)
- At step 7, when `<lane worktree>` already exists and is not this run's lane (another goal took the path after this goal's step 3), stop with a named message or pick another lane letter? (The command, step 7)
- Should step 11 shut down teammates before the archive commit, so a late `TaskCompleted` from a released run's teammate does not fall to rules 4 or 5? (The done gate)

## Open

- verify 2 [blocking] Step 12 wrote into the archived results table after the goal branch is merged and gone: fixed after verification round 2, not verified (step 12 now only reports the summed cost and says when it differs from the archived table)
