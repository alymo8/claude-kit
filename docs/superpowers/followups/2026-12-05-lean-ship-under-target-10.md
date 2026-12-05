# Follow-up: Quality holds over the same 3 runs: no PR merged to `main` within 7 days of a run fixes a defect in lines that run's PR added

- **Spec:** docs/superpowers/specs/2026-12-05-lean-ship-under-target-design.md
- **Row:** 10
- **Check:** manual
- **Command:** For each PR merged to `main` within 7 days of each run, `git blame` the lines its diff removes or changes on the commit before it, and check whether any come from that run's squash commit
- **Pass:** no such PR; any hit is recorded as Evidence on the ledger entry
- **Trigger:** after 3 /ship runs
- **Status:** open

## Evidence

## Decision
