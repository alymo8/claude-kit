# Plan gate: Lean `/ship` under its cost targets Implementation Plan

- **Plan:** docs/superpowers/plans/2026-12-05-lean-ship-under-target.md
- **Plan SHA-256:** f8e5104ea5ee390cd30e978ffb9ed35d28e193e6cd408119c37c25ec342d1baf
- **Spec:** docs/superpowers/specs/2026-12-05-lean-ship-under-target-design.md
- **Spec SHA-256:** ec2606df47a7726c7c040a5dafd406461960d2789cb0225e8df23ac3ae9cc7fe
- **Verdict:** pass-with-decisions
- **Decisions approved:** 2026-12-05
- **Approved by:** /ship (auto)
- **Date:** 2026-12-05
- **Rounds:** 3 discovery + 0 verification

## Plan-introduced decisions

- D1 (Task 5): the report finds a run's repo as `--project`, else (under `--all`) the first transcript `cwd` that exists; the default-branch ref is the first of `origin/HEAD`, `origin/main`, `origin/master`, `main` that resolves; plan names come from any `docs[\/]+superpowers[\/]+plans[\/]+<name>.md` mention (relative or absolute, `/` or `\`), tried from the last mention back; any git failure means no plan
- D2 (Task 1): the eval reply has a fixed shape (a `## Dispatch` numbered list, then a `## I open` list of paths only); both cases share one prompt and one fixture and differ only in graders; each `scaffold.sh` copies the live `ship.md`, and `references/ship-plan.md` only when it exists
- D3 (Task 2): the writer prompt drops today's existing-plan sentences and adds "Do not offer an execution choice."; the gate runner copies the plan and its record to the scratchpad before its first dispatch on any plan, writer-made or existing
- D4 (Task 3): a cap above 3 discovery or 2 verification rounds counts as 3 or 2; "verification round 2" wording becomes "verification round V"; `Round caps:` goes directly below `Verdict`, so `/ship`'s later lines land above it
- D5 (Task 4): the `Blocked:` stop rule extends the existing review-finding stop-rule bullet; in step 5 a `Blocked:` counts no CI attempt by itself, each pushed fix counts one
- D6 (Task 1): the `ship.md` size test measures the file as a CRLF checkout on every platform (LF bytes plus one per line, `< 19_798`), replacing today's raw `<= 19_800`

## Findings fixed

- round 1 [blocking] Task 3's expected output is wrong when Task 3 runs before Task 2: Step 5 now expects no `TASK_3` xfail and allows the one `TASK_2` xfail in `test_lite_build.py` until Task 2 merges
- round 1 [minor] `Ruling:` fallback outside `/ship`: Task 1 Step 11 says to note it in the commit message when no ledger exists
- round 1 [minor] spec-index step unmapped: Coverage map names Task 7 Step 1 as housekeeping
- round 2 [blocking] Task 5's real-transcript check used the wrong project folder: Step 6 now runs `--ship --project ../..` and says what `no transcripts found` means
- round 2 [minor] uncommitted `docs/superpowers/README.md`: Context says it may show as modified until Task 7
- round 2 [minor] `followups.py --check` output: expected `ok: <n> entries`
- round 2 [minor] isort in `test_plan_gate_skill.py`: `import pytest` in its own block above `from helpers`
- round 2 [minor] step-4 replacement ends mid-line: Task 4 Step 2 says how to join the rest of the line
- round 2 [minor] D and V meaning two things: the record paragraph says caps, not `Rounds:` counts
- round 3 [minor] red-suite `case.yaml` given as a diff: now written out in full
- round 3 [minor] signed commits break the test repo: the test `git` helper adds `commit.gpgsign=false`

## Open

- none
