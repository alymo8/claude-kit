# Gate: Parallel runs measure only the run, merge checks-first items as expected red, and guard the machine

- **Spec:** docs/superpowers/specs/2026-12-08-parallel-run-measures-design.md
- **Spec SHA-256:** e8907656d7e820062c7dea305476c162037795003a8ebaf385a5b3fca0edfe8a
- **Verdict:** pass
- **Date:** 2026-12-08
- **Rounds:** 3 discovery + 1 verification

## Key decisions

- Checks-first items merge as `expected red` instead of holding the checks commit until the items that make it pass (owner's pick); other lanes sync and keep working.
- Outstanding expected reds live in `LANES.md` `## Expected red`, one line per check file naming every item, in any lane, it waits on; a line clears when all have merged and the file passes; a file still failing after that is red, goes back to the last named item's lane and is marked ` (due)`; the release starts only with the section empty.
- The done gate (`task_gate.py`) exits 0 whatever the checks return, still logging, for a `(checks first)` task subject and for every task while `## Expected red` has an entry; a missing worktree or unclaimed teammate still exits 2. This amends ADR 0007 and ADR 0065 (new ADR 0070).
- A run's cost and asks use a time window, from the `coordinator: start goal/<name>` commit to the release PR's `mergedAt`, both read from `gh pr view --json commits,mergedAt`; the run's `Session:` ids still pick the rows.
- Machine guards: keep-awake where the agent has the tool (else a one-line warning); `docker info` before the coordinator's checks in runs marked `Needs Docker: yes`, 3-minute wait, then ask the owner; `hold checks` / `held` / `resume` around the coordinator's checks at steps 8 and 10, up to 10 minutes. Lanes still run their own checks at the same time.
- No eval: unit, hook and text tests, plus an after-merge measure on the next real `/parallel` run (row 5).
- New test files; the existing parallel and task-gate tests are frozen and must pass unchanged.

## Findings fixed

- round 1 [blocking] Later merges while an expected red is outstanding have no rule: added the `## Expected red` section and the rule that merges failing only in listed files record expected red without blocking.
- round 1 [blocking] Lanes that sync the expected-red check files cannot commit or close tasks: lanes commit when failures are only in listed files; the done gate exits 0 while an entry is outstanding.
- round 1 [blocking] The run's start time has no source left at step 12 or for row 5: start and end come from `gh pr view --json commits,mergedAt`.
- round 1 [minor] ADR 0007's index row is not updated: Scope, ADR section and row 4 cover it.
- round 1 [minor] Row 4's follow-up grep already passes: replaced with greps for the 2026-12-08 decision and row 4's re-arm.
- round 2 [blocking] A checks-first item's checks may need several items to pass: one line per check file listing every item it waits on.
- round 2 [blocking] Lane-facing rules for expected red are not placed where lanes read them: lane-worker steps 1, 5, 6 and LANES.md "Definition of done" carry the exception; row 3 names them.
- round 2 [minor] Step 7 is edited but not listed in Scope: added.
- round 2 [minor] Frozen bullet omits the existing test files row 4 runs: added the five paths.
- round 2 [minor] ADR file Status lines and the "narrows ADR 0007" wording: Status-line edits in Scope; 0070 "amends" 0007.
- round 3 [blocking] A listed file that still fails after all its items merge is treated as expected red forever: such a failure is red; the release requires `## Expected red` empty.
- round 3 [blocking] Row 4 does not check the ADR files' Status lines: exact target Status lines in Scope; row 4 greps both ADR files.
- round 3 [minor] Lane sync after an expected-red merge: other lanes are told to sync.
- round 3 [minor] Hold checks at step 11 has no lanes to hold: limited to steps 8 and 10.
- verify 1 [minor] The lane exception still covers a file whose named items have all merged: the coordinator marks such a line ` (due)` and the lane exception skips it (fixed after the last verification round).

## Plan questions

- Does session detection (`is_parallel_session`) use the whole transcript, and is an in-window owner message's gap to a pre-window assistant record counted, capped or dropped? (Design, The run's window)
- For a checks-first task with failing checks, `passed` records the checks (false); confirm the log fields. (Design, Done gate)
- Where do `<start>` and the end come from for a run with no release PR, or when the start commit is missing from `gh pr view --json commits` (its commit list may be capped)? (Design, The run's window)
- Are `--from`/`--to` refused without `--parallel`; is a lone flag open-ended; is a time with no offset read as UTC; what is row 1's "unchanged output" compared against? (Design, The run's window; row 1)
- When is keep-awake released, and which command starts Docker on each platform? (Design, Machine guards)
- Where does `(checks first)` sit relative to the template's `- done when <check>.` clause, so the step 7 task subject still ends with it? (Design, Checks-first items)
- Which lines under `## Expected red` count as entries beyond `- ` lines (comments, blank lines)? (Design, Checks-first items)

## Open

- none
