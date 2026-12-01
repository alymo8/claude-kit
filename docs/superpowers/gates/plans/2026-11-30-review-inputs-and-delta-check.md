# Plan gate: Review inputs and delta check Implementation Plan

- **Plan:** docs/superpowers/plans/2026-11-30-review-inputs-and-delta-check.md
- **Plan SHA-256:** c9ba19dbb81fd8ca4e36cea15b8f45d624463a7ff0ab34d0a6ff1171cdd783ac
- **Spec:** docs/superpowers/specs/2026-11-30-review-inputs-and-delta-check-design.md
- **Spec SHA-256:** 051d3c82bc00e3f118d537006f08bae7f25db84689b994d345595f392c1df1f7
- **Verdict:** pass-with-decisions
- **Decisions approved:** 2026-11-30
- **Approved by:** /ship (auto)
- **Date:** 2026-11-30
- **Rounds:** 2 discovery + 0 verification

## Plan-introduced decisions

- Imports that resolve outside the repo root (`@~/` and absolute paths included) are skipped: not read and not listed (Task 1)
- A plan gate record whose `Plan SHA-256` no longer matches the plan is still passed as `<plan record>`, not treated as `none`; `<plan record>` is `none` when no plan is given (Task 1)
- "Left" delta findings are Minor findings plus Critical or Important findings that could not be verified; the PR body lists each under the `Delta review:` line, the unverified ones marked `unverified` (Task 2)
- Step 6 keeps a single push, after the delta check's fixes; the `agent-kit:review` fixes are committed and tested but not pushed before the delta check (Task 2)

## Findings fixed

- round 1 [blocking] Version bump breaks `test_version_is_1_2_0`: Task 3 now replaces it with `test_version_is_1_3_0` (`== "1.3.0"`) and lists it among the tests expected to fail first
- round 1 [blocking] Full checks in Tasks 1 and 2 would fail on lite drift: both tasks now run `python scripts/build-lite.py` before the full check and commit `lite`
- round 1 [minor] Size-budget wrap ambiguous: Task 2 Step 3 says the block's first line continues after "it is the frozen stop rule. " and every line keeps the block's breaks, indented 3 spaces
- round 1 [minor] Task 3's expected lite changes incomplete: any other changed path must be one the build generates
- round 2 [minor] Layout of the kept final sentence ambiguous: it follows `push.` on the same line, not re-wrapped

## Open

- none
