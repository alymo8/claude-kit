# Plan gate: `/ship` asks nothing mid-run Implementation Plan

- **Plan:** docs/superpowers/plans/2026-12-01-ship-without-midrun-waits.md
- **Plan SHA-256:** 8e7e3f872def23cff12100b92398aeafa2c10714f0935b17144804e2b2f6910a
- **Spec:** docs/superpowers/specs/2026-12-01-ship-without-midrun-waits-design.md
- **Spec SHA-256:** 7662f38af1838176d3f71d4708ff4ab35b7a4f3eed94e5a8807071ed89e74b2a
- **Verdict:** pass-with-decisions
- **Decisions approved:** 2026-12-01
- **Approved by:** /ship (auto)
- **Date:** 2026-12-01
- **Rounds:** 1 discovery + 0 verification

## Plan-introduced decisions

- A taken open question is stored as a `Question:` line in the SDD ledger (next to `Ruling:` and `Reviewed:`), and a stop's handoff carries it from there (Task 3).
- Questions taken after step 7 reach the PR body in step 9, through `gh pr edit --body-file` just before `gh pr merge` (Task 3).
- A fix for a failed user check gets no delta review, the same as a CI fix (Task 3).
- A `checks:` rerun jumps to step 8b only if `gh pr checks` exits 0 on the remote head and the local worktree, re-added from `origin/feat/<slug>` if it is gone, has `HEAD` equal to `headRefOid`; otherwise it runs as a normal resumed run (Task 3).
- `ship.md`'s size budget in `tests/test_ship_command.py` goes up from 18,500 to 19,800 bytes, and only step 1's jump and the Stop-rule text are added to `ship.md`; step 8b, the rebase rule, the PR-body update and the `Done:` lines go in `ship-finish.md` (Task 3).
- Step 8b runs the frozen check before pushing the `Checks-passed:` commit, and that commit's subject is `Your checks passed` (Task 3).

## Findings fixed

- round 1 [minor] Step 9 merge-sentence replacement can duplicate "step 8.": Task 3 Step 4 (b) now names the old text as `step 8. Then` plus the `gh pr merge` line, so the new text (which starts with `step 8.`) replaces it without repeating it.

## Open

- none
