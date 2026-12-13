# ADR 0070: Parallel runs measure only the run, merge checks-first items as expected red, and guard the machine

- **Status:** accepted; amended by [ADR 0073](0073-parallel-on-lean-ship.md) (done-gate and lane parts)
- **Date:** 2026-12-09

## Context

The first real `/parallel` run missed row 7 of the parallel-mode spec for three reasons: cost was measured over whole sessions, so time outside the run was counted; the merge gate rejected checks-first plans, whose checks commit fails until a later item lands; and the machine (sleep, a stopped Docker daemon, load during the coordinator's checks) interrupted the run. The design is in [the parallel run measures spec](../../docs/superpowers/specs/2026-12-08-parallel-run-measures-design.md).

## Decision

- **The run's window, not more session ids.** Start and end come from `gh pr view <n> --json commits,mergedAt`, passed to `token-report.py --parallel` as `--from` and `--to`, so only records inside the window count and no run-log field is added.
- **Checks-first items merge as `expected red`**, with one `## Expected red` line per check file in `LANES.md` listing every item that must merge before it passes. Rejected: holding the checks commit until the item that makes it pass.
- **The done gate exits 0 for a `(checks first)` subject and while an entry is outstanding, still logging the failure.** The coordinator's merge-time check stays the gate.
- **Machine guards:** keep-awake for the run, `docker info` for runs marked `Needs Docker: yes`, and `hold checks` around the coordinator's checks so lanes idle while they run.

## Consequences

- Amends [ADR 0065](0065-parallel-mode.md) and [ADR 0007](0007-hooks-are-python-exit-zero.md), which stay accepted.
- Checked by `tests/test_token_report_window.py`, `tests/test_task_gate_checks_first.py` and `tests/test_parallel_run_measures.py`.
- Row 5 (the next real `/parallel` run) is measured through the follow-up ledger.
