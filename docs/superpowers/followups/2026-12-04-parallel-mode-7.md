# Follow-up: On the first real `/parallel` run after the merge, in a repo using the kit, with 2 lanes: at least 2 items merged per hour of owner active time, every question to the user inside a "Waiting on you" block, no lane edit outside its owned files without a recorded reassignment, checks green after every merge

- **Spec:** docs/superpowers/specs/2026-12-04-parallel-mode-design.md
- **Row:** 7
- **Check:** measure
- **Command:** `python plugin/scripts/token-report.py --parallel --project <that repo>` and that repo's `docs/coordination/archive/<date>-<goal>/RUN-LOG.md`
- **Pass:** summed over the project's `/parallel` sessions whose start-to-end span overlaps the span from the archived RUN-LOG's first row to its last (one run per repo, so an overlap is this run), merges in the archived `merges.txt` / (owner active minutes / 60) >= 2 and unblocked asks = 0; every merge in `merges.txt` (lane read from its subject's prefix) changes only files the archived `LANES.md` gives that lane, or has a reassignment note; every RUN-LOG merge row's checks are green
- **Trigger:** after 1 /ship run (spec: "after 1 /parallel run"; a `/parallel` release adds a plan, so it counts; check that the run was a `/parallel` one)
- **Status:** decided

Measure a run that did not overlap another goal's run in the same repo; with overlapping runs, sum only the rows whose `id` is one of that run's `Session:` entries in its archived `RUN-LOG.md`.

## Evidence

- 2026-12-07: read the first real run's archive in a private project repo (`docs/coordination/archive/2026-12-06-system-health-metrics-for-production/`, 2 lanes) and ran `token-report.py --parallel` on it: 6 merges in `merges.txt`; owner active minutes 61 for its coordinator session (162 summed over both overlapping coordinator sessions), so 5.9 (or 2.2) merges per hour, met; every merge changes only its lane's owned files, met; unblocked asks 3 (4 summed), missed, all asked after the release (merge an unrelated PR, provision dev, start a plugin session), none during the run; merge-row checks not all green, missed: a1 and a2 red by design (checks-first items), test isolation reruns owed after an overnight sleep and a Docker outage, and the full gate on the goal tip had 26 load timeouts plus 9 pre-existing CRLF failures. Verdict: missed.

## Decision

2026-12-08: fix forward: count asks only within the run's span, let checks-first items be red by design, and add the run log's rules (keep the machine awake, check Docker before heavy runs, full suite only when lanes are idle).
