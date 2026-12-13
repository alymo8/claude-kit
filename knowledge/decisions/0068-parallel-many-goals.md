# ADR 0068: `/parallel` runs several goals per repository

- **Status:** superseded by [ADR 0073](0073-parallel-on-lean-ship.md)
- **Date:** 2026-12-06

## Context

`/parallel` ([ADR 0065](0065-parallel-mode.md)) ran one goal per repository: its goal worktree, lane worktrees, lane branches, teammate names and gate log had fixed names, so a second goal in the same checkout could not start. Agent Teams allows one team per session and stores each team under a session-derived name, so two coordinator sessions have two separate teams. The design is in [the many-goals spec](../../docs/superpowers/specs/2026-12-05-parallel-many-goals-design.md).

## Decision

- **Every run-specific name carries the goal name:** goal worktree `.worktrees/goal-<name>`, lane worktrees `.worktrees/<name>-<lane>`, lane branches `lane/<name>/<lane>`, teammates `<name>-<lane>`, and one gate log per goal, `.claude/gate-log/task-completed-<name>.jsonl`.
- **One coordinator session per goal** (Agent Teams' one team per session); several goals run at once in one checkout, and `/parallel continue [<name>]` resumes one.
- **A goal worktree is known by its `goal/<name>` branch**, not its folder name alone; the done gate takes the goal from `teammate_name` split at its last `-`.
- **The legacy `.worktrees/goal` layout resumes unchanged** and is not migrated.

## Consequences

- Concurrent runs share the machine's CPU, memory and any fixed test-database name; the kit does not isolate them, and step 3 warns in one line when another goal is live.
- A run's cost is the sum of the `token-report.py --parallel` rows of its own `Session:` rows in `RUN-LOG.md`.
- Two concurrent teams in one checkout are checked on the first real use (spec row 4); the fallback is a second coordinator in a separate clone.
- Amends ADR 0065.
