# Gate: `/ship` review: full repo rules, no generated files, approved plan decisions, and a bug check on late fixes

- **Spec:** docs/superpowers/specs/2026-11-30-review-inputs-and-delta-check-design.md
- **Spec SHA-256:** 051d3c82bc00e3f118d537006f08bae7f25db84689b994d345595f392c1df1f7
- **Verdict:** pass
- **Date:** 2026-11-30
- **Rounds:** 1 discovery + 0 verification

## Key decisions

- Generated paths are found through `.gitattributes` `linguist-generated`, read with `git check-attr`; this repo marks `lite/**` (Decisions, Design 3)
- Generated paths are left out of both reviewers' diffs but stay in the frozen check (Design 3)
- The 400-word limit stays, with a priority ranking and a `Left out: <n>` tail (Decisions, Design 3)
- The delta bug check runs exactly once per `/ship` run, on everything after `<reviewed-sha>`, through `superpowers:requesting-code-review`; its own fixes are not re-reviewed (Decisions, Design 2)
- Delta-check Critical/Important findings are fixed; Minor findings go to the PR body; a decision the spec does not settle triggers the existing stop rule (Design 2)
- Standards inputs follow `@` imports recursively up to 5 hops, and include nested `CLAUDE.md`/`AGENTS.md` only for folders the diff touches (Design 1, Decisions)
- Decisions approved in the plan gate record are not scope creep for the spec reviewer (Design 4)
- `/ship-fast`, hand-merged PRs and moving capture-learnings before review are out of scope; `/ship-many` changes only through what it inherits (Scope Out)
- New ADR 0059 amends ADR 0041 (which stays accepted with an "Amended by ADR 0059" note); plugin version goes to 1.3.0 (Scope In)

## Findings fixed

- round 1 [minor] Garbled wording in success criterion 3: reworded to "running the merged `review/SKILL.md` (read from the file) with base `19f7c4c^`".
- round 1 [minor] ADR 0041 amendment bookkeeping: Scope now says 0041 stays `accepted` and gets a one-line `Amended by ADR 0059` note.

## Plan questions

- Are `@~/` and absolute imports followed, skipped or listed unread? Is an import that leaves the repo root followed? (Design 1)
- One push at the end of step 6, or one push before the delta check and another after it? (Design 2)
- Which findings count as "left" in the Delta review line, and are unverified Critical/Important findings listed in the PR body? (Design 2)
- Is `<plan record>` `none` when no plan is given? Is a record whose `Plan SHA-256` no longer matches the plan ignored or treated as `none`? (Design 4)

## Open

- none
