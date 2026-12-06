# Gate: Coordinator playbook: timely briefs, self-cleaning sessions and one integration branch

- **Spec:** docs/superpowers/specs/2026-12-05-coordinator-playbook-design.md
- **Spec SHA-256:** 1649c63de9f287895c8db1c773d2adbce8a198bdbeafe047fc076d293334eb3c
- **Verdict:** pass
- **Date:** 2026-12-05
- **Rounds:** 3 discovery + 1 verification

## Key decisions

- A coordinator playbook reference (`plugin/references/coordinating.md`) plus an integration script, over rules-only text or stretching `/parallel`'s goal branch
- Updates appear only in the coordinator's own conversation; nothing is sent outside the app
- The coordinator stops at one integration PR; the user merges to `main` and deploys
- Autonomous merging into the integration branch and archiving done children are standing instructions, overriding the app's default ask
- Children open no PR of their own and are never started with `/ship`, `/ship-fast` or `/ship-many`
- ADR 0066's "carry on with the reversible answer" stays; a child ends its turn only on a question with no reversible answer
- No polling: the coordinator checks linked sessions on every wake and stays idle by delegating its own work
- `integrate.py merge` resets a failed merge, so every pushed integration commit is green
- A child that starts sessions merges its grandchildren into its own child branch with `git merge --no-ff` plus checks, never creates an `integration/` branch and never runs Release; their Needs-you items go into its own `needs-user` report
- The lite copy of the playbook names no kit script and no `/ship-many` or `/parallel`; plain git commands stand in for `integrate.py`
- `/parallel` and `/ship-many` are unchanged
- New ADR 0068 (or the next free number) amends ADR 0066

## Findings fixed

- round 1 [blocking] lite/ would not carry the playbook: Scope adds the `build-lite.py` change to scan the rules text for references; the rule-change section says how the path resolves in lite
- round 1 [blocking] Criterion 5 did not check the ADR: `tests/test_coordinating_playbook.py` asserts the ADR and index row; row 5 runs it
- round 1 [blocking] Status table vs Needs-you order contradiction: the table section now says the Needs you block comes first
- round 1 [minor] Frozen list adds the two test files backing rows 2 and 3
- round 1 [minor] ADR number reads "0068, or the next free number"
- round 1 [minor] Purpose names `/archive-session` as Vibe-only
- round 2 [blocking] Footer's no-PR rule vs children started with `/ship`: children get a task or spec, never `/ship`, `/ship-fast` or `/ship-many`; recorded in Decisions
- round 2 [minor] Rule bullet capped at 250 characters, with the Parallel mode coach bullet named as the first text to shorten
- round 2 (plan question settled) the clean-worktree check now comes before archiving
- round 3 [blocking] Lite copy would fail `build-lite.py --check`: script, scripts-path and command mentions sit in full-only marks with lite-only git equivalents; row 2 asserts no `integrate.py` in lite
- round 3 [blocking] Grandchild coordinators would open a PR: they apply only the non-release sections and merge into their own branch
- round 3 [minor] Rule bullet says merging and archiving happen without asking
- round 3 [minor] Criterion 6 uses `gh pr list --state all --base main --json headRefName`
- round 3 [minor] Version bump is the next free minor at merge time
- verify 1 [minor] Grandchild Needs-you items and status go into the child's reports; "integration branch" means the child's own branch there

## Plan questions

- Which tool a child uses to message the coordinator's `local_…` id (`SendMessage` or the app's session `send_message`) (Child brief footer)
- How a coordinator-resolved "mechanical" conflict is checked and pushed: documented sequence with the `integrate: <B>` message, or a script flag (Done, archive and verify; The integration script)
- Whether `start` refuses a branch that exists locally, on the remote, or either, and the exit code for other failures (The integration script)
- Whether `status` lists only `integrate: <B>` merges, excluding the Release merge of `origin/main` (The integration script)
- How the eval's fixture and the playbook reach the agent (prompt or scaffolded file), the user turn, and the run count (Success criteria row 4)
- Which spec the release review uses when a batch has several (Release)
- Default moment to create the integration branch: first `done` or batch start (Integration branch)
- Handling of a conflict or failing check when merging `origin/main` in Release step 1 (Release)
- How `auto` permission mode is set for children and the fallback where it is not allowed (Child brief footer)

## Open

- none
