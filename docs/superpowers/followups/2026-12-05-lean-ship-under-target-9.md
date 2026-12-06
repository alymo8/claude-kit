# Follow-up: Over the next 3 real `/ship` runs, the median cost per plan task is at most 0.92M and every run's peak main context is under 250k

- **Spec:** docs/superpowers/specs/2026-12-05-lean-ship-under-target-design.md
- **Row:** 9
- **Check:** measure
- **Command:** `python plugin/scripts/token-report.py --ship --project <repo-root>`
- **Pass:** the median of the `per task` cells of the three rows dated after the merge, computed by hand from the report, ≤ 0.92M; every `peak ctx` < 250,000
- **Trigger:** after 3 /ship runs
- **Status:** open

## Evidence

## Decision
