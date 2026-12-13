# Follow-up: Quality holds over the same 3 runs: no PR merged to `main` within 7 days of a run fixes a defect in lines that run's PR added

- **Spec:** docs/superpowers/specs/2026-12-05-lean-ship-under-target-design.md
- **Row:** 10
- **Check:** manual
- **Command:** For each PR merged to `main` within 7 days of each run, `git blame` the lines its diff removes or changes on the commit before it, and check whether any come from that run's squash commit
- **Pass:** no such PR; any hit is recorded as Evidence on the ledger entry
- **Trigger:** after 3 /ship runs
- **Status:** decided

## Evidence
- 2026-12-13: blamed the lines each PR merged within 7 days of #97, #98 and #101 changes, on its parent: only #102 (thin harness, v3.0.0) and #105 (one /parallel on lean /ship, v3.1.0) touch those runs' lines, and both are redesigns that replace or remove the features, not defect fixes; #103, #104, #106 and #107 touch none. Verdict: met.

## Decision
2026-12-13: keep: no defect fixes in the runs' lines within 7 days.
