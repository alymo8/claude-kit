# Plan gate: Executable success criteria and behaviour evals Implementation Plan

- **Plan:** docs/superpowers/plans/2026-12-03-executable-checks.md
- **Plan SHA-256:** 291194f52da00603d72314d7dde760835dc88b1675198384c5b42f96fee3e881
- **Spec:** docs/superpowers/specs/2026-12-03-executable-checks-design.md
- **Spec SHA-256:** cb5057e389986163027d46fd6762063b6b79702263777185197e836d9892afe7
- **Verdict:** pass-with-decisions
- **Decisions approved:** 2026-12-03
- **Approved by:** /ship (auto)
- **Date:** 2026-12-03
- **Rounds:** 2 discovery + 0 verification

## Plan-introduced decisions

- A spec with a missing or unparseable Date gets the new rules (`L7-table`, `L10-eval-row`), not `L7-criterion` (Task 2) — spec says: "For specs whose `- **Date:**` is 2026-12-04 or later"
- The grader finds the check-5 finding by a fixed title, `Checks not written first`, which the new rubric tells the reviewer to use; the Task 1 baseline run therefore fails because that title is missing under the old rubric (Tasks 1, 3) — spec says: "a deterministic grader passes when the review has a `[blocking]` finding under check 5 that names Task 1 … so the eval proves the new rule and not the old one"
- The eval runs only the plan gate's reviewer step (tools `Read`, `Glob`, `Grep`; `max_turns: 30`) as two cases, `flags/` and `passes/`, sharing one `fixture/`; each scaffold copies the plugin's current rubric into the workspace (Task 1) — spec says: "The plan settles … whether the case runs the whole skill or only its reviewer step, within `max_turns` of 30"
- Plan-gate check 5 is reworded: a task that makes a Task 1 check pass no longer has to write its own failing test, and checks-first applies only when the spec's Success criteria are a table (Task 3) — spec says: "Later tasks make them pass"; it does not limit checks-first to table specs
- `/ship` adds `--no-publish`, `--trust-plugin` and `--scaffold` only when the Command lacks them, and overrides any value the Command gives for `--ablation`, `--output-dir`, `--report` and `--max-cost-usd` (Task 4) — spec says: "`/ship` always adds `--no-publish`, `--trust-plugin` and `--ablation none` … adds `--output-dir <dir>` and `--report <dir>/report.html`"
- A new ledger line, `Eval-fix: <row #> <attempt> <HEAD_SHA>`, is written after each eval fix commit and counted on resume (Task 4) — spec says: nothing
- Nine `ship.md` wording trims, including removing "Do not ask for confirmation at any step." from the opening paragraph, on the grounds that the next sentence already overrides every ask (Task 4) — spec says: "the plan shortens existing `ship.md` wording without changing behaviour"
- The **After-merge checks** section goes after Hardening proposals and before Verification in the `/ship` PR body, and is left out when there are no `after merge` rows (Task 4) — spec says: nothing on placement
- `docs/setup.md` gains a `CLAUDE_KIT_EVAL_MAX_USD` row, which `tests/test_docs.py::test_setup_guide_lists_every_env_switch` requires for row 8 (Task 4) — spec says: nothing (`docs/setup.md` is not in Scope)

## Findings fixed

- round 1 [blocking] Trim 2 deletes a phrase a test checks for: trim 2 now cuts only "again"; "rerunning `/ship` is not an answer" stays; replacement trims added (git lock retry tail, "Do not ask for confirmation at any step."); claim about tested phrases corrected
- round 1 [blocking] The rule for unparseable dates breaks the existing `test_l2_bad_date`: Task 1 updates that test to expect `(29, "L7-table")` too, under `@TASK_2`
- round 1 [minor] Text appended to checks 1 and 8 given as broken backtick spans: now fenced Markdown blocks with the exact wording
- round 1 [minor] Trim 7 dropped PR-title guidance: trim removed; the "(backticks and punctuation kept)" rule stays
- round 1 [minor] `check_table` with no Success criteria section: returns `[]`, as `check_criteria` does
- round 2 [minor] Where L7-table problems are reported, double report on a wrong header: report lines stated per problem; no row checks run after a wrong header; "no rows" counts raw table lines
- round 2 [minor] Task 5 home-path grep ran before staging: now `git add`, then the grep on the staged diff, then commit

## Open

- none
