# Gate: `/ship` asks nothing mid-run, batches your checks before the merge, and opens its report with one status line

- **Spec:** docs/superpowers/specs/2026-12-01-ship-without-midrun-waits-design.md
- **Spec SHA-256:** 7662f38af1838176d3f71d4708ff4ab35b7a4f3eed94e5a8807071ed89e74b2a
- **Verdict:** pass
- **Date:** 2026-12-01
- **Rounds:** 3 discovery + 0 verification

## Key decisions

- `/ship` stops once, after green CI and just before the merge, for every check only the user can do, instead of merging first (D1)
- A choice deferred to the build is a blocking spec-gate `open-what` finding under new check 10; no seventh class (D3)
- Plans may not contain waiting steps; user-only checks go in a `## Your checks` section, enforced by the P12 phrase-list lint scoped to task bodies (D6)
- The checks confirmation is an empty commit with a `Checks-passed:` trailer, valid while no later commit touches a file; a rebase that resolved conflicts drops it (D4)
- After the session ends, the answer comes back as `/ship <spec> checks: all pass | fail <n> <seen>`; with an open PR and green CI the run jumps to step 8b (D7)
- An open question not settled by the spec, plan or stop rules takes the recommended reversible answer and is listed under Your questions; existing stop rules are unchanged (D5)
- Every `/ship` and `/ship-fast` final message, stops included, starts with a `Done:`, `Ready:` or `Stopped:` status line
- `/ship-many`, `/ship-fast`'s interview and plans already written are out of scope (D2)
- One new ADR, 0061, and a minor version bump

## Findings fixed

- round 1 [blocking] Design edits `ship-fast.md` but Scope In left it out: added to Scope In; Scope Out reworded
- round 1 [blocking] `Stopped:` form lived only in files read at the end of a run: moved to the Stop rules intro of `ship.md` and `ship-fast.md`
- round 1 [blocking] `/ship-fast` stops that write no handoff: added the `no handoff written` form
- round 1 [blocking] nothing put `## Your checks` in a `/ship-fast` task list: step 3 gains an optional section
- round 1 [minor] criterion 3 counted three forms but listed four strings: reworded
- round 1 [minor] P12 matches product-behaviour prose: D6 names the workaround
- round 1 [minor] no ADR 0061 summary: added
- round 2 [blocking] criterion 5 failed on an existing 2026-12-01 plan: limited to this spec's own plan
- round 2 [blocking] no way to give the checks answer to a resumed run: `checks:` argument and jump to step 8b (D7)
- round 2 [blocking] rebase-conflict rule placed in different steps: written in step 9, which drops `Checks-passed:` commits
- round 2 [blocking] ADR 0061 left out D3, the convention and D6: added
- round 3 [minor] "nothing left for you" next to items still listed: now "no questions for you", counting Your questions only
- round 3 [minor] "opening paragraph" ambiguous: named as the paragraph starting "Invoking `/ship`"
- round 3 [minor] ADR 0061 omitted D7: added
- round 3 [minor] `argument-hint` unchanged: spec gives the new hint

## Plan questions

- Where is each taken open question recorded (ledger line, handoff, file) so step 12 and a resumed run can list it? (Design, open questions)
- Is the PR body updated when a question is answered after step 7? (Design, open questions)
- Does a fix for a failed check get step 6's delta review before step 8? (Design, step 8b)
- Does P12 reuse spec-lint's task splitter and fence handling, and where does code-span stripping live? (Design, Plans)
- On a `checks:` rerun, how does the jump find or recreate the `feat/<slug>` worktree, and which `HEAD` (local or remote tip) must be green? (Design, step 8b)
- Which new text stays in `ship.md` and which moves to `ship-finish.md` to stay under 20,000 bytes? (Success criterion 7)
- Do the P12 phrases in this change's own plan steps sit in code spans or fences, so the plan passes P12? (Success criteria 1, 5)

## Open

- none
