# ADR 0065: `/parallel` runs one goal as a coordinator plus 2-3 Agent Teams lanes

- **Status:** superseded by [ADR 0073](0073-parallel-on-lean-ship.md) (amended before by 0068, 0070)
- **Date:** 2026-12-04

## Context

One session drives one spec today, so the user's attention scales with the sessions they drive. A hand-run pilot (one 12-item spec, 2 lanes, about 2 hours of build time, 7 short user replies) showed that a coordinator with a few lanes can carry one goal with little user input. The design is in [the parallel mode spec](../../docs/superpowers/specs/2026-12-04-parallel-mode-design.md).

## Decision

- **`/parallel` runs one goal as a coordinator plus 2-3 Agent Teams lanes** on a goal branch from `origin/main`, releasing through `/ship` steps 5 to 11.
- **Each parallel tool keeps one job:** `/parallel` for one goal whose lanes talk, `/ship-many` for independent specs, `parallel-tasks` inside a lane, `/ship` for one spec.
- **The merge-time check is the gate.** The `TaskCompleted` hook may exit 2 as an early warning, which amends ADR 0007 for that hook event only.
- **The rules gain a coach** that proposes `/parallel`, never as the default, for builds with two or more independent parts.
- **Full plugin only, Claude Code only, experimental.**

## Consequences

- The environment switches go in the launch shell or a repo's `.claude/settings.local.json`, never user settings.
- The release updates the goal branch by merge, not rebase (the recommended `git push --force*` deny).
- Row 7 of the spec is measured after the first real run.
