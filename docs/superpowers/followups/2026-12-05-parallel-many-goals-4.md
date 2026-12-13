# Follow-up: Two `/parallel` coordinator sessions in one repo, each with its own goal and at least one lane, run at the same time: each lane's finished task is gated by its own goal's checks (its line in its own `task-completed-<name>.jsonl`), neither run touches the other's worktrees or branches, and releasing the first keeps `.claude/agents/lane-worker.md` for the second

- **Spec:** docs/superpowers/specs/2026-12-05-parallel-many-goals-design.md
- **Row:** 4
- **Check:** manual
- **Command:** each goal's `.claude/gate-log/task-completed-<name>.jsonl`, `git worktree list` and `git branch --list "lane/*"` after the first release
- **Pass:** each log holds only its goal's teammates; after the first release the second run's worktrees, branches and `lane-worker.md` remain
- **Trigger:** after 1 /ship run (spec: "after 1 /parallel run with two goals"; a `/parallel` release adds a plan, so it counts; check that the run overlapped a second goal's run)
- **Status:** decided
- **Re-armed at:** b79ce7b5ee3788ec66fab842e3f0a296bd2913ed (1 more)

## Evidence

- 2026-12-07: read a private project repo's two runs: the health metrics release merged 2026-12-06 20:10Z and the medication check run started 2026-12-06 22:01Z, so the runs never overlapped; no `task-completed-<name>.jsonl` gate logs remain to check. Verdict: not enough evidence.
- 2026-12-13: #105 (v3.1.0) removed the lane model this row measures (`task_gate.py`, the `task-completed-<name>.jsonl` gate logs, `lane-worker.md`, `LANES.md`); `/parallel` children now ship their own specs, so the criterion can no longer be checked. Verdict: not enough evidence.

## Decision
2026-12-13: keep: the lane model it measures was removed in #105 (v3.1.0); nothing left to check.
