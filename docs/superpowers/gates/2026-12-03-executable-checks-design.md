# Gate: Success criteria become a table of executable checks, written first, with behaviour evals for prompt changes

- **Spec:** docs/superpowers/specs/2026-12-03-executable-checks-design.md
- **Spec SHA-256:** cb5057e389986163027d46fd6762063b6b79702263777185197e836d9892afe7
- **Verdict:** pass
- **Date:** 2026-12-03
- **Rounds:** 3 discovery + 1 verification

This record replaces the earlier one, after the user removed the skip path
(evals were skipped outside Claude Code or without a plugin root).

## Key decisions

- Success criteria become a six-column table (#, Criterion, Check, Command, Pass, When) with six check types; `after merge` rows name a trigger, are exempt from plan-gate checks 1, 5 and 8, and are listed under **After-merge checks** in the `/ship` PR body until the follow-up ledger (spec #1) exists
- `L7-table` and `L10-eval-row` apply only to specs dated 2026-12-04 or later; the 40 existing specs are not converted
- A spec that changes a skill, command or hook in a plugin root needs at least one `before merge` eval row, or a `No eval:` decision
- Behaviour evals use the built-in `claude plugin eval`, not a kit runner; every agent running `/ship` (Vibe and Codex included) needs the `claude` CLI
- No skip path: `/ship` never merges with an `eval` row unrun or failing at the current plugin code; it stops when it cannot run one (no CLI, no plugin root at the Command's target, threshold below 1.0 or fewer than 3 runs, cost ceiling, setup error) (user's choice)
- Evals cover core behaviour only; every `eval` row's Pass is fixed at "all runs pass (threshold 1.0)", enforced by `L7-table` and `/ship`
- A row's plugin root is the directory its Command targets; other manifest directories (`lite/`) do not count for the skip rule; for `L10-eval-row` any manifest directory counts
- `/ship` runs eval rows before every push it makes (steps 5 to 9, including the capture-learnings push and the post-rebase push), always with `--no-publish`, `--trust-plugin`, `--ablation none`, `--scaffold`, output and report outside the repo; it re-runs a row only when the plugin root changed since its `Eval-passed:` SHA
- Eval fix attempts have their own counter of 3, separate from CI
- No default cost ceiling; `CLAUDE_KIT_EVAL_MAX_USD` is opt-in (author's call)
- Spec-gate check 9: the eval cases a row runs (the `--case` glob's matches under `<plugin root>/evals/`, or all) must be frozen, else `blocking` (`wrong-build`)
- Checks-first is a plan-gate rule: Task 1 creates and runs every missing check and shows it failing
- The first eval case's flagged plan has a failing test in every task, so only the new checks-first rule can flag it; the build plan runs it against the unchanged rubric first
- This spec's plan lists its own row 9 as a coverage-map note, not under Your checks
- `/ship-fast`, lite evals, other eval runners and scheduled runs are out of scope; only the eval case is frozen; ADR 0062; version 1.6.0

## Findings fixed

- round 1 [blocking] After-merge checks PR section had no file in Scope: added `plugin/references/pr-body.md` to Scope In and to row 5
- round 1 [blocking] Plan-gate exemption touched checks outside Scope: checks 1, 5 and 8 all exempt `after merge` rows; row 4 covers it; Decision for this spec's row 9
- round 1 [blocking] Unclear which pushes run evals: every push `/ship` makes, steps 7 and 9 named
- round 1 [minor] Row 9 could pass checking nothing: counts specs that have an eval row
- round 1 [minor] Spec anatomy update unchecked: row 7 greps the table header
- round 2 [blocking] Frozen-bullet count wrong: 4 of 40, not 7
- round 2 [blocking] Row 3's eval could pass without the change: flagged fixture has a failing test in every task; plan runs the case against the unchanged rubric first
- round 3 [blocking] Criterion 7 passed two files to spec-lint: two commands
- round 3 [blocking] Purpose example named the wrong file: `references/ship-finish.md`
- round 3 [blocking] Ambiguous plugin root with two manifests: the Command's target
- round 3 [blocking] Pass cell allowed any eval threshold: fixed at 1.0, enforced
- round 3 [blocking] Check 9 could not resolve a `--case` glob: reworded to the matching case directories
- round 3 [minor] "Never skips" beside a skip rule: reworded to "never merges with a row unrun or failing"
- round 3 [minor] Row 9 trigger: runs of specs with an eval row
- verify 1 [minor] Row 1 lacked the eval-Pass rule: added
- verify 1 [minor] Stop reason misnamed for `--runs`: "threshold below 1.0 or fewer than 3 runs", listed in row 5

## Plan questions

- How the flagged fixture plan is built, the case and grader layout and names, whether `--case "plan-gate-checks-first*"` matches them all, and how the sandboxed agent reaches `plugin/skills/plan-gate/rubric.md` (First eval case)
- Which exact pattern the grader matches to find the check-5 finding on Task 1, without matching unrelated findings on the good plan (First eval case)
- Does L10 walk up a new path's existing ancestors to find the manifest? (Lint rules)
- Which rules does a spec with a missing or unparseable Date get? (Lint rules)
- Does `/ship` add only missing flags, or all of them, and are repeated flags safe? (/ship)
- Which ledger line records each eval fix attempt so a resume counts them? (/ship)
- Does the step 8/9 pushes rule need a pointer in `plugin/references/ship-finish.md`? (/ship)
- Where the After-merge checks section goes in the PR body order, and whether it is left out when empty (The criteria table)
- Which test asserts that the lite lint reference holds both new rules? (Success criteria row 6)
- Which `ship.md` wording to shorten to stay under 20,000 characters (/ship)

## Open

- none
