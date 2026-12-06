# Follow-up: On the first real `/parallel` run after the merge, in a repo using the kit, with 2 lanes: at least 2 items merged per hour of owner active time, every question to the user inside a "Waiting on you" block, no lane edit outside its owned files without a recorded reassignment, checks green after every merge

- **Spec:** docs/superpowers/specs/2026-12-04-parallel-mode-design.md
- **Row:** 7
- **Check:** measure
- **Command:** `python plugin/scripts/token-report.py --parallel --project <that repo>` and that repo's `docs/coordination/archive/<date>-<goal>/RUN-LOG.md`
- **Pass:** summed over the project's `/parallel` sessions whose start-to-end span overlaps the span from the archived RUN-LOG's first row to its last (one run per repo, so an overlap is this run), merges in the archived `merges.txt` / (owner active minutes / 60) >= 2 and unblocked asks = 0; every merge in `merges.txt` (lane read from its subject's prefix) changes only files the archived `LANES.md` gives that lane, or has a reassignment note; every RUN-LOG merge row's checks are green
- **Trigger:** after 1 /ship run (spec: "after 1 /parallel run"; a `/parallel` release adds a plan, so it counts; check that the run was a `/parallel` one)
- **Status:** open

Measure a run that did not overlap another goal's run in the same repo; with overlapping runs, sum only the rows whose `id` is one of that run's `Session:` entries in its archived `RUN-LOG.md`.

## Evidence

## Decision
