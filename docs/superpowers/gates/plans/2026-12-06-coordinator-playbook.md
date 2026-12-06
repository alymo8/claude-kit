# Plan gate: Coordinator playbook Implementation Plan

- **Plan:** docs/superpowers/plans/2026-12-06-coordinator-playbook.md
- **Plan SHA-256:** 5a054c307a8d0a6fe3fe2251535fcbea376fbfc2dcae10de234a788b207c4587
- **Spec:** docs/superpowers/specs/2026-12-05-coordinator-playbook-design.md
- **Spec SHA-256:** 1649c63de9f287895c8db1c773d2adbce8a198bdbeafe047fc076d293334eb3c
- **Verdict:** pass-with-decisions
- **Decisions approved:** 2026-12-06
- **Approved by:** /ship (auto)
- **Date:** 2026-12-06
- **Rounds:** 3 discovery + 0 verification

## Plan-introduced decisions

- D1: a child reports with `SendMessage` to the coordinator's `local_…` id, which the coordinator reads from `get_session {"session_id": "self"}`; the fallback is the app's `send_message` with `session_id: "parent"` (Task 3)
- D2: a mechanical conflict the coordinator resolves itself follows a documented git sequence with an `integrate: <branch>` message, not a script flag (Task 3)
- D3: `start` refuses (exit 2) when the branch exists locally, on `origin`, or the worktree folder exists; every other failure exits 1; `--name` must match `[A-Za-z0-9][A-Za-z0-9._-]*`; the branch is created with `--no-track` (Task 2)
- D4: `status` lists only first-parent merges in `origin/main..HEAD` whose subject starts with `integrate: `, oldest first, leaving out the Release merge (Task 2)
- D5: the eval inputs reach the agent as scaffolded files (`eval-inputs/` plus a copied playbook); the user turn is "Where are we with the sessions?"; 3 runs, read-only tools, regex graders (Task 1)
- D6: with several specs, Release runs `agent-kit:review` once per spec (Task 3)
- D7: the integration branch is created at the first child's `done` report, never at batch start (Task 3)
- D8: in Release step 1, a mechanical conflict is resolved; any other conflict is aborted and becomes a Needs you item; a failing check is fixed by a subagent's commit, else the branch is reset to the tip noted before the merge and the failure becomes a Needs you item (Task 3)
- D9: children start with `permission_mode: "auto"` only when the coordinator runs in `auto` or `bypassPermissions`; otherwise they inherit, and a child's mode is never raised (Task 3)
- D10: the playbook's eighth section is "How you hear from children", added first to the seven Scope names (Task 3)
- D11: a permission-prompt item in the Needs you block gets options (A approve it in its window, B deny it there) and a recommendation (Task 3)
- D12: `tests/test_skill_size.py::test_every_reference_file_is_read_by_a_command` also reads `plugin/rules.md`, a test outside the spec's Scope list (Task 3)
- D13: ADR 0066 gets an "Amended by" line (Task 5)
- D14: a done child counts as pushed when `git fetch origin <branch>` succeeds and `git rev-list origin/<branch>..<branch>` prints nothing; `git branch -D` runs only after an `is-ancestor` check against the integration branch; a refused `archive_session` keeps the child's row and pauses steps 4 to 6 (Task 3)

## Findings fixed

- round 1 [blocking] Done-step git commands misreport "pushed" and fail to delete the child branch: step 1 checks the push with `git fetch origin <branch>` plus `git rev-list origin/<branch>..<branch>`; step 4 confirms `merge-base --is-ancestor` against the integration branch, then uses `git branch -D` (D15, later D14)
- round 1 [minor] Plain git replaces the spec's lite-only blocks: recorded as a decision (reverted in round 2)
- round 1 [minor] Release mechanical conflict reused the `integrate:` message: Release step 1 now spells out the sequence with git's default merge message
- round 1 [minor] No instruction when `archive_session` refuses: Done step 3 keeps the child's row, puts the reason in Next or a Needs you item, and stops steps 4 to 6 for it
- round 2 [blocking] D14 contradicted the spec's lite-only mechanism: each plain-git paragraph after a full-only script call now sits in a `lite-only` block, as the spec says; the shared-text decision is removed and the Architecture line updated
- round 2 [minor] Inject margin depends on the checkout path: Task 3 Step 6 says so and sets a 9,450 threshold for shortening the coach bullet
- round 2 [minor] Session link template invited a doubled `local_` prefix: the Status table says `local_<id>` is the `sessionId` as `list_sessions` gives it
- round 2 [minor] Task 5 commit omitted playbook edits from eval fixes: the commit step adds the playbook and its lite copy when Step 5 changed them
- round 3 [minor] Inject-margin check had no measuring command: Task 3 Step 6 gives the hook command that prints the inject length and its expected value
- round 3 [minor] Eval retry loop had no stop condition: at most 3 edit-and-rerun rounds, then report the failing graders as a blocker
- round 3 [minor] `merge` push after `start --no-push` was unspecified: `merge` pushes with `-u origin integration/<N>`
- round 3 [minor] Decision list out of order: D13 now precedes D14

## Open

- none
