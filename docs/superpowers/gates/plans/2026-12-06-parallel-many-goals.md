# Plan gate: Parallel mode, many goals Implementation Plan

- **Plan:** docs/superpowers/plans/2026-12-06-parallel-many-goals.md
- **Plan SHA-256:** 14205f84c4f497b296dd84799d14dbd202044a91163d8ef312e801245ce71e18
- **Spec:** docs/superpowers/specs/2026-12-05-parallel-many-goals-design.md
- **Spec SHA-256:** b34c7f3182604aa0bd2a65852dce8a61f63bdb0a051aeeea155499f31a674f7a
- **Verdict:** pass-with-decisions
- **Decisions approved:** 2026-12-06
- **Approved by:** /ship (auto)
- **Date:** 2026-12-06
- **Rounds:** 2 discovery + 0 verification

## Plan-introduced decisions

- D1: a new reference `plugin/references/parallel-runs.md` holds "Session rows", "Finding a run" and "A run's cost", pointed to from steps 3, 10 and 12, so `parallel.md` stays under 20,000 bytes; the Run names table stays in `parallel.md` (Task 4)
- D2: `<session id>` (first 8 characters of `${CLAUDE_SESSION_ID}`) is defined once in the command's Run names; when empty or unexpanded, the coordinator uses the newest `token-report.py --parallel` row's `id`, else writes `Session: unknown` plus an Incidents row, and step 12 names that session as missing (Task 4)
- D3: step 3's live-run stop matches a live run named `<name>` or `<name>-<n>` and names that run in `/parallel continue <that name>` (Task 4)
- D4: step 7 stops with "it already exists and is not this run's", naming the path or branch, when a lane worktree or branch already exists at first spawn; never picks another letter; added to Stops (Task 4)
- D5: step 11 shuts down every teammate as soon as every lane item is merged, before the full checks and the archive commit (Task 4)
- D6: a release-time Session row goes to the archived `RUN-LOG.md`, is committed with the step's next commit and never pushed on its own; step 12 reads the run's `Session:` ids from the archived `RUN-LOG.md` on `origin/main` after `git fetch origin`, plus its own `<session id>` when that row did not reach `origin/main` (Task 4)
- D7: for a teammate no live goal claims, the log line's `worktree` is `null` and stderr lists the live goals sorted and joined by `, ` (Task 2)

## Findings fixed

- round 1 [blocking] Public-repo check matches its own line once the plan is committed: Task 6 Step 4 greps `[u]sers/`
- round 1 [minor] README edit's old text spans line breaks: the collapse note covers Steps 3 to 10
- round 1 [minor] The reference named `${CLAUDE_SESSION_ID}`: reworded to `<session id>`
- round 2 [minor] Notation for inline old text used unevenly: note says ` / ` marks a break only where it helps

## Open

- none
