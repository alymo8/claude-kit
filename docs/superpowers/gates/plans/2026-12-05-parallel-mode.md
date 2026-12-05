# Plan gate: Parallel mode Implementation Plan

- **Plan:** docs/superpowers/plans/2026-12-05-parallel-mode.md
- **Plan SHA-256:** af58fff2735f3ea123575c9079da3ec3ceb6ee601c1b4587f11b5fd84d5ac1c4
- **Spec:** docs/superpowers/specs/2026-12-04-parallel-mode-design.md
- **Spec SHA-256:** 48da97f0a2ac015791d655ea91a101d31b3749435eb1674b1fc8f7fa4740be1e
- **Verdict:** pass-with-decisions
- **Decisions approved:** 2026-12-05
- **Approved by:** /ship (auto)
- **Date:** 2026-12-05
- **Rounds:** 3 discovery + 1 verification

## Plan-introduced decisions

- The routing eval grants `Read`, `Glob`, `Grep` and `Edit` (run with `--allow-tools Edit`), its scaffold copies `parallel-questions.md` into the workspace, its graders are regex only, and the reference fixes one "Waiting on you" block shape (`Options: (a) ...; (b) ...`, `I recommend (<letter>)`, the heading once per reply) (Task 1, Task 5).
- The coach eval loads the full `plugin/rules.md` as the scaffold's `CLAUDE.md`, grants `Edit` and `Write` (run with `--allow-tools Edit Write`), and grades "no file outside `docs/` created or changed" only as no new top-level file, none under `server/`, `client/`, `src/`, `tests/`, and unchanged `server/README.md` and `client/README.md`; edits to `CLAUDE.md`/`README.md` and new files in other folders are not caught (Task 1).
- The done gate logs only calls past the three inert checks (so repos with no live run never get `.claude/gate-log/`), skips blank and `#` lines, splits with `shlex.split(posix=True)` on every platform, treats a missing executable as exit 127, and treats a `teammate_name` not matching `[A-Za-z0-9][A-Za-z0-9_-]*` as a missing worktree (Task 2).
- `--parallel` reports weighted tokens only (`--dollars` has no effect), its teammates column sums every `subagents/*.jsonl` (gate and review subagents included, said in the header), it prints a `date` column after `end` and a closing `total` line, and the first owner message with no assistant record before it adds 0 minutes (Task 3).
- `/parallel` is user-only (`disable-model-invocation: true`); on the user's yes to the coach, the agent gives the `/parallel` line to type (Task 5, Task 6).
- `<name>` for goal text is the first five words, slugged, at most 40 characters, with `-2`/`-3` on a clash; a spec written from goal text is `<today>-<name>-design.md`; the archive date is the archive commit's date (Task 5).
- The release keeps the run ledger in the goal plan's SDD workspace, writes stop handoffs with `agent-kit:handoff`, lands the archive commit after the full checks and before `/ship` step 5's first push, and does `/ship` step 9 with `git merge origin/main` and a plain push instead of rebase and `--force-with-lease`, so step 8b's stop can fire again (Task 5, Task 7).
- `/parallel continue` finds where to resume from the files (commits, spec, a `Spec approved:` Owner row in `RUN-LOG.md`, plan gate record, placeholder `LANES.md`, an archive folder not on `origin/main` means the release); a gated spec with no `Spec approved:` row stops again for approval; with no commit beyond `origin/main` it finishes step 3 in the existing goal worktree (skipping `git worktree add`); it re-adds missing lane worktrees and STATUS files, and re-adds the goal worktree only from a single local `goal/*` branch (Task 5).
- The coordinator commits its coordination-file edits after each batch (after step 6, each merge row, each routing round), and every goal and lane git command uses `git -C <worktree>` (Task 5).
- A reassignment note lives in the receiving lane's Owns list in `LANES.md` and the RUN-LOG Owned cell reads `reassigned: <path>`; a cross-lane engineering decision is a `- Decided <date>: <decision> (<why>)` line under `LANES.md`'s Common rules (Task 4, Task 5).
- The template's `## Checks` block holds one comment line until step 6 fills it (Task 4).
- `tests/test_publish.py` skips `docs/next-steps/archive/` in its name check, and the untracked originals in the main checkout are deleted only once each matches its committed copy byte for byte (Task 8).
- Step 4 never reuses an existing spec gate record (unlike `/ship` step 0): it always re-runs a full `agent-kit:spec-gate`, accepting the extra cost, and always stops for the user's approval; the approval request goes in the "Waiting on you" block (facts, options (a) approve / (b) change something, a recommendation), logged as an `Asked:` Owner row and the reply as `Spec approved: "<the user's words>"`, both In block `yes`, committed in the goal worktree (D14, Task 5).

## Findings fixed

- round 1 [blocking] Plan question on gate-record reuse not answered: added D14 (step 4 always runs spec-gate and stops for approval), a "Plan questions answered" line, and the rule in Task 5 Step 4's "Steps 4 and 5" bullet.
- round 2 [blocking] `continue` skipped the spec approval D14 stops for: D14 and the "Steps 4 and 5" bullet record a `Spec approved:` Owner row; D8 and the "Step 10" bullet stop again for approval when a gated spec has no such row.
- round 3 [blocking] Spec approval asked outside the "Waiting on you" block (breaks row 7): D14, the Stops and "Steps 4 and 5" bullets and the reference text put it (and the release's checks stop) in the block; rows logged In block `yes`.
- round 3 [blocking] False claim that spec-gate is quick with a valid record: D14 now says it is a full gate costing more than `/ship` step 0's reuse.
- round 3 [minor] D14 logged only the reply: an `Asked:` Owner row is added when the coordinator stops.

## Open

- none
