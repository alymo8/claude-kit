# Plan gate: Follow-up ledger Implementation Plan

- **Plan:** docs/superpowers/plans/2026-12-04-followup-ledger.md
- **Plan SHA-256:** 774669e4fc924f16991dbe60d0c410e29a1f9d4f5061df903b840988a8ffb9a8
- **Spec:** docs/superpowers/specs/2026-12-04-followup-ledger-design.md
- **Spec SHA-256:** 4341a730f7b7377a95a08fada5b728fb0e6da9c1c92563b108d30a809123e875
- **Verdict:** pass-with-decisions
- **Decisions approved:** 2026-12-04
- **Approved by:** /ship (auto)
- **Date:** 2026-12-04
- **Rounds:** 1 discovery + 0 verification

## Plan-introduced decisions

- D1: row 3's eval runs with `--allow-tools Edit`. The cases grant only Read, Glob, Grep and Edit, and the scaffold runs `followups.py --due` and the fixture Command and saves their output. The eval therefore tests entry choice, verdict, question and record, not the temporary-worktree mechanics. Row 3's Command differs from the spec's by the added flag, because `claude plugin eval` withholds Edit without the operator grant and refuses any shell grant on Windows (Task 1, Task 4).
- D2: `plugin/references/eval-rows.md` gains a rule that `/ship` adds `--allow-tools` for each of Edit and Write that the matched cases' `allowed_tools` name, never Bash or PowerShell. This changes `/ship` behaviour for every eval row and touches a file outside the spec's Scope. This branch's own `/ship` run loads the main checkout's copy, so row 3's flag must be added by hand (Task 5).
- D3: the hook runs for Vibe, Codex and Cursor through `run.py` (it is not added to `CLAUDE_ONLY`), and `/follow-ups` gets a generated wrapper skill (Task 3, Task 4).
- D4: `/follow-ups` is user-only (`disable-model-invocation: true`) (Task 4).
- D5: `--due` and the hook list an open entry with an unreadable trigger even when it is not yet on the ref. `--due` skips undecodable files and files whose Status is not `open`, and `--check` reports them (Task 2, Task 3).
- D6: `--rearm` exits 1 on a decided entry, an unreadable trigger, a missing file, a non-positive count, a date that is not after today, or a missing ref. A date earlier than the original is allowed (Task 2).
- D7: `/follow-ups` always gathers fresh evidence and appends a new line. `/follow-ups <entry>` reports `already decided` on a decided entry, and reviews an open entry even when it is not due (Task 4).
- D8: the executable-checks seed (row 9) counts qualifying runs from the seed's own start commit (Task 8).
- D9: the `Add follow-up ledger entries` commit runs the frozen check (and, in the full plugin, `followups.py --check`) but not the full suite, and is pushed on its own after the capture-learnings push (Task 4).
- `/follow-ups` never writes the words "revert" or "roll back", not even to say they are not offered (Task 4).

## Findings fixed

- round 1 [minor] Task 6 Step 3 insertion point falls mid-line: the new Prune lines now go after the bullet's last line (`in it stays true.`).
- round 1 [minor] Task 7's Depends on line is too narrow: changed to `Task 1, Task 4, Task 5, Task 6`, and Interfaces names `references/followups.md`.

## Open

- none
