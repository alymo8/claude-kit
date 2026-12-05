# Gate: Lean `/ship` gets under its cost targets: separate plan gating and a coordinating main session

- **Spec:** docs/superpowers/specs/2026-12-05-lean-ship-under-target-design.md
- **Spec SHA-256:** ec2606df47a7726c7c040a5dafd406461960d2789cb0225e8df23ac3ae9cc7fe
- **Verdict:** pass
- **Date:** 2026-12-05
- **Rounds:** 1 discovery + 1 verification

## Key decisions

- Cost is measured per plan task: baseline 1.31M per task over 9 named runs, target 0.92M; peak main context under 250k on every run
- Structural cuts only, no model or effort changes; F3 stays separate
- Plan writer and plan gate run as two separate fresh subagents; step-3 prompts move to `references/ship-plan.md`
- Plan gate capped at 2 discovery + 1 verification under /ship only; manual runs keep 3 + 2; caps recorded in the gate record
- Both whole-branch reviews (SDD's bug hunt and step 6's `agent-kit:review`) and the delta check stay unchanged
- Red suites and red CI go to a fresh fix subagent in step 4 (incl. parallel-tasks' after-wave suite under /ship), step 5 and step 8's CI loop; steps 3, 6, 8b and frozen-check exit 2 keep main-session fixing; a second non-decision `Blocked` falls back to main-session debugging
- `token-report.py --ship` gains `tasks` and `per task` columns; criterion 9 is the median over the three post-merge rows
- The behaviour eval is a dry run graded on the last message, the only frozen evaluator
- ADR 0067 amends ADRs 0020 and 0037; old follow-up gets an Evidence line, not reopened; version 2.3.0

## Findings fixed

- earlier run, round 1 [blocking] ADR 0067 amends more ADRs than named: §5 names 0020 and 0037 (0041 and 0060 untouched after the user kept both reviews)
- earlier run, round 1 [blocking] Eval read rule and grader target: dry-run eval graded by regex on `last_message`, checks only the scaffold's `src/` and `tests/`
- earlier run, round 1 [blocking] Gate runner vs `decisions not approved`: both `ok:` and `decisions not approved` keep today's routing
- earlier run, round 1 [blocking] Criterion 10 counterfactual: now a `git blame` check of fix PRs within 7 days
- earlier run, decision: dropping SDD's final review removed the bug hunt; the user chose (a), keep both reviews, and old §3 was removed
- round 1 [blocking] Purpose baseline figures: restated from the 9 named runs (median 7.95M, peak 264k, 5 of 9 above 250k); per-task baseline unchanged
- round 1 [blocking] No-reading rule reach: limited to the test and CI fix loops, exceptions named
- round 1 [minor] bytes not characters; row 7 test file in the not-frozen entry; criterion 6 greps 0020; criterion 9 median over post-merge rows

## Plan questions

- How does the report find the repo, the default-branch ref (`origin/HEAD`, else `main`) and the repo-relative plan path for each run, including absolute worktree paths and `--all`? (§4)
- What answer format does the eval prompt require so a regex can tell files the main session opens from paths handed to the fix subagent (e.g. separate "Dispatch:" and "I open:" lists)? Does each case have its own prompt? Does `scaffold.sh` copy `ship.md` and `ship-plan.md` from the live plugin? (§6)
- Which of today's step-3 prompt sentences does the writer keep, drop or add (existing-plan lines; "do not offer an execution choice")? (§1)
- Are caps above 3/2 ignored or clamped; does "verification round 2" wording become "round V"; in what order do `Round caps:`, `Stopped on irreversible`, `Decisions approved` and `Approved by` appear? (§2)
- Where does the `Blocked:` stop-rule text go, and does a step-5 `Blocked:` count as one of the CI attempts? (§3)

## Open

- none
