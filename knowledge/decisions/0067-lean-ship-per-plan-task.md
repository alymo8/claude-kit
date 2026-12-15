# ADR 0067: Lean `/ship` measured per plan task, with split plan gating and a coordinating main session

- **Status:** superseded by 0074 (was: accepted)
- **Date:** 2026-12-05

## Context

The lean `/ship` orchestrator ([ADR 0037](0037-lean-ship-orchestrator.md))
missed its cost criterion. Over the 9 `/ship` runs from 2026-11-24 to
2026-12-04 the median run cost 7.95M cost-weighted tokens, with a median
peak main context of 264k and 5 runs above 250k. Its flat target (at most
70% of a 4.5M baseline) partly measured feature size, and the baseline's
transcripts are gone. The plan subagent, whose context grew through the
plan gate's rounds, was half the subagent spend; the main session grew by
reading code while debugging red suites. Design:
[the spec](../../docs/superpowers/specs/2026-12-05-lean-ship-under-target-design.md).

## Decision

- **Cost is measured per plan task.** Baseline 1.31M per task over those 9
  runs; target 0.92M (a 30% cut), with every run's peak main context under
  250k. `token-report.py --ship` prints `tasks` and `per task`.
- **Plan writing and plan gating are two fresh subagents** in `/ship` step 3
  (`plugin/references/ship-plan.md`); under `/ship` the gate runs at most 2
  discovery rounds and 1 verification round.
- **The plan gate's 3 + 2 round limits
  ([ADR 0020](0020-gates-end-with-verification.md)) can be lowered by its
  caller**, and a capped run records `Round caps:`. Run by hand, it keeps
  3 + 2.
- **Red suites and red CI go to a fresh fix subagent** in `/ship` steps 4,
  5 and 8 and in `parallel-tasks`' after-wave suite under `/ship`; in those
  loops the main session does not read source or test files to work out a
  problem. Steps 3, 6, 8b and a frozen-check exit 2 keep main-session
  fixing, and a second non-decision `Blocked:` falls back to it.
- **No model or effort change** (harness-audit item F3 stays separate), and
  both whole-branch reviews stay.

## Consequences

- Planning and review cost about the same at any plan size, so small plans
  read as expensive per task; the reader of the follow-up weighs that.
- Checked after merge over the next 3 real `/ship` runs (spec rows 9 and
  10, in the follow-up ledger).
- Amends ADR 0037 and ADR 0020.
