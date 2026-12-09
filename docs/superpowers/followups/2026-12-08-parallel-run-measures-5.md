# Follow-up: On the next real `/parallel` run after the merge, in a repo using the kit: every Merges row's Checks after is `green` or `expected red: ...`, and `## Expected red` is empty at the release; `token-report.py --parallel --from <start> --to <merged>` over the run's `Session:` ids shows 0 unblocked asks; no Incidents row names a sleep stall or a Docker outage that the run did not recover from by itself

- **Spec:** docs/superpowers/specs/2026-12-08-parallel-run-measures-design.md
- **Row:** 5
- **Check:** measure
- **Command:** `gh pr view <release PR> --json commits,mergedAt` for `<start>` and `<merged>`, then `python plugin/scripts/token-report.py --parallel --project <that repo> --from <start> --to <merged>`, and that repo's archived `RUN-LOG.md`
- **Pass:** all three hold
- **Trigger:** after 1 /ship run (spec: "after 1 /parallel run"; a `/parallel` release adds a plan, so it counts; check that the run was a `/parallel` one)
- **Status:** open

## Evidence

## Decision
