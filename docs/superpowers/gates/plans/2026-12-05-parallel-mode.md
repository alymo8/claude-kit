# Plan gate: Parallel mode Implementation Plan

- **Plan:** docs/superpowers/plans/2026-12-05-parallel-mode.md
- **Plan SHA-256:** a5e622bd37cf8ae3da3cda52ec30327d6d3785d8f629aeb57ff9b1c614df13f4
- **Spec:** docs/superpowers/specs/2026-12-04-parallel-mode-design.md
- **Spec SHA-256:** 8ba77c3f36d56f9ea7e5115e076ef740c53a74a923ada7a699c90427025095a7
- **Verdict:** pass-with-decisions
- **Decisions approved:** 2026-12-05
- **Approved by:** /ship (auto)
- **Date:** 2026-12-05
- **Rounds:** 3 discovery + 1 verification

## Plan-introduced decisions

- The routing eval grants `Read`, `Glob`, `Grep` and `Edit` (run with `--allow-tools Edit`), its scaffold copies `parallel-questions.md` into the workspace, its graders are regex only, and the reference fixes one "Waiting on you" block shape (`Options: (a) ...; (b) ...`, `I recommend (<letter>)`, the heading once per reply) (Task 1, Task 5).
- The coach eval loads the full `plugin/rules.md` as the scaffold's `CLAUDE.md`, grants `Edit` and `Write`, and grades "no file outside `docs/` created or changed" only as no new top-level file, none under `server/`, `client/`, `src/`, `tests/`, and unchanged `server/README.md` and `client/README.md`; edits to `CLAUDE.md`/`README.md` and new files in other folders are not caught (Task 1).
- The done gate logs only calls past the three inert checks (so repos with no live run never get `.claude/gate-log/`), skips blank and `#` lines, splits with `shlex.split(posix=True)` on every platform, treats a missing executable as exit 127, and treats a `teammate_name` not matching `[A-Za-z0-9][A-Za-z0-9_-]*` as a missing worktree (Task 2).
- `--parallel` reports weighted tokens only (`--dollars` has no effect), its teammates column sums every `subagents/*.jsonl` (gate and review subagents included, said in the header), it prints a `date` column after `end` and a closing `total` line, and the first owner message with no assistant record before it adds 0 minutes (Task 3).
- `/parallel` is user-only (`disable-model-invocation: true`); on the user's yes to the coach, the agent gives the `/parallel` line to type (Task 5, Task 6).
- `<name>` for goal text is the first five words, slugged, at most 40 characters, with `-2`/`-3` on a clash; a spec written from goal text is `<today>-<name>-design.md`; the archive date is the archive commit's date (Task 5).
- The release keeps the run ledger in the goal plan's SDD workspace, writes stop handoffs with `agent-kit:handoff`, lands the archive commit after the full checks and before `/ship` step 5's first push, and does `/ship` step 9 with `git merge origin/main` and a plain push instead of rebase and `--force-with-lease` (the recommended `git push --force*` deny), so step 8b's stop can fire again (Task 5, Task 7).
- `/parallel continue` finds where to resume from the files (commits, spec, plan gate record, placeholder `LANES.md`, an archive folder not on `origin/main` means the release); with no commit beyond `origin/main` it finishes step 3 in the existing goal worktree (skipping `git worktree add`); it re-adds missing lane worktrees and STATUS files, and re-adds the goal worktree only from a single local `goal/*` branch (Task 5).
- The coordinator commits its coordination-file edits after each batch (after step 6, each merge row, each routing round), and every goal and lane git command uses `git -C <worktree>` (Task 5).
- A reassignment note lives in the receiving lane's Owns list in `LANES.md` and the RUN-LOG Owned cell reads `reassigned: <path>`; a cross-lane engineering decision is a `- Decided <date>: <decision> (<why>)` line under `LANES.md`'s Common rules (Task 4, Task 5).
- The template's `## Checks` block holds one comment line until step 6 fills it (Task 4).
- `tests/test_publish.py` skips `docs/next-steps/archive/` in its name check, and the untracked originals in the main checkout are deleted only once each matches its committed copy byte for byte (Task 8).

## Findings fixed

- round 1 [blocking] Manifest test needed the literal `git merge --no-ff` while Task 5 writes `git -C <goal> merge --no-ff`: the Task 1 test now asserts `merge --no-ff`.
- round 1 [minor] `import pytest` placement would fail ruff's isort rule: Steps 4 and 5 put it in the third-party group.
- round 1 [minor] README said every hook exits 0 and its Network list lacked `/parallel`: Task 2 Step 4 names the `task_gate.py` exception; Task 5 Step 6 adds `/parallel` to the Network paragraph.
- round 1 [minor] Stops list left out the spec approval: Task 5 always stops for the user's one-line approval after a passing spec gate.
- round 1 [minor] Coach eval does not catch every change outside `docs/`: D2 states exactly which paths are graded.
- round 1 [minor] Routing eval passing before the reference exists: Task 1 Step 11 says rerun once, then record it.
- round 1 [minor] Wrong count of allowed `{{...}}` placeholders: Global Constraints points to `ALLOWED`.
- round 2 [blocking] README replacement would delete the `CLAUDE_KIT_*` sentence: the replacement text now keeps it.
- round 3 [blocking] `--parallel` output left out the spec's `date` column: added after `end`, `-` in the total line.
- round 3 [minor] README insertion split a paragraph: the `/parallel` paragraph goes directly before `## Network`.
- round 3 [minor] "Redo step 3" unclear on resume: D8 finishes step 3 in the existing goal worktree.
- verify 1 [minor] D8's step-3 resume list left out the upstream unset: D8 now says the rest of step 3 except `git worktree add`, the upstream unset included.

## Open

- none
