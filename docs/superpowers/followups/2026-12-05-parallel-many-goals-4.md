# Follow-up: Two `/parallel` coordinator sessions in one repo, each with its own goal and at least one lane, run at the same time: each lane's finished task is gated by its own goal's checks (its line in its own `task-completed-<name>.jsonl`), neither run touches the other's worktrees or branches, and releasing the first keeps `.claude/agents/lane-worker.md` for the second

- **Spec:** docs/superpowers/specs/2026-12-05-parallel-many-goals-design.md
- **Row:** 4
- **Check:** manual
- **Command:** each goal's `.claude/gate-log/task-completed-<name>.jsonl`, `git worktree list` and `git branch --list "lane/*"` after the first release
- **Pass:** each log holds only its goal's teammates; after the first release the second run's worktrees, branches and `lane-worker.md` remain
- **Trigger:** after 1 /ship run (spec: "after 1 /parallel run with two goals"; a `/parallel` release adds a plan, so it counts; check that the run overlapped a second goal's run)
- **Status:** open

## Evidence

## Decision
