# Follow-up: Over the next 3 real `/ship` runs, the median cost per plan task is at most 0.92M and every run's peak main context is under 250k

- **Spec:** docs/superpowers/specs/2026-12-05-lean-ship-under-target-design.md
- **Row:** 9
- **Check:** measure
- **Command:** `python plugin/scripts/token-report.py --ship --project <repo-root>`
- **Pass:** the median of the `per task` cells of the three rows dated after the merge, computed by hand from the report, ≤ 0.92M; every `peak ctx` < 250,000
- **Trigger:** after 3 /ship runs
- **Status:** decided

## Evidence
- 2026-12-13: ran `python plugin/scripts/token-report.py --ship --project <repo-root>` on origin/main: the 3 runs after the merge (2026-12-06, 2026-12-06, 2026-12-08) cost 1,167,558, 2,014,400 and 1,228,479 per task (median 1.23M) with peak ctx 222,888, 323,310 and 257,324. v3.0.0 (#102, ADR 0071) has since made a thinner `/ship` the default. Verdict: missed.

## Decision
2026-12-13: keep: target missed, but v3.0.0 (#102) replaced this pipeline as the default /ship.
