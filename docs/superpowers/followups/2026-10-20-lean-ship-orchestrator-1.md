# Follow-up: median `/ship` total cost at least 30% below the baseline, with peak main context under 250k

- **Spec:** docs/superpowers/specs/2026-10-20-lean-ship-orchestrator-design.md
- **Row:** 1
- **Check:** measure
- **Command:** `python plugin/scripts/token-report.py --ship --project <repo-root>`
- **Pass:** median total ≤ 70% of the 4.5M baseline; peak main context < 250k
- **Trigger:** on 2026-12-04
- **Status:** decided

## Evidence

- 2026-11-30: ran `python plugin/scripts/token-report.py --ship` over 4 full `/ship` runs (2026-11-24 to 2026-11-28): median total 5.6M cost-weighted tokens (main 1.9M, subagents 3.7M); peak main context median 202k, with two runs at 274k and 264k. Verdict: missed.
- 2026-12-05: re-measured 9 runs (2026-11-24 to 2026-12-04) for docs/superpowers/specs/2026-12-05-lean-ship-under-target-design.md: median total 7.95M, peak 264k, 1.31M per plan task; its new criterion is tracked in docs/superpowers/followups/2026-12-05-lean-ship-under-target-9.md. Verdict: missed.

## Decision

2026-12-05: fix forward: keep the lean orchestrator and bring the median /ship cost and peak main context under the targets in a follow-up spec.
