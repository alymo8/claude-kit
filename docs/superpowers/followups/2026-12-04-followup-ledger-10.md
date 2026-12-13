# Follow-up: Over the next 3 `/ship` runs of specs with an `after merge` row, every such row gets a ledger entry and no new pending note for it lands in auto-memory

- **Spec:** docs/superpowers/specs/2026-12-04-followup-ledger-design.md
- **Row:** 10
- **Check:** manual
- **Command:** Read `docs/superpowers/followups/` and the PR bodies of those runs, and the `memory:` lines of their Learnings summaries
- **Pass:** 3 of 3 runs: one entry per `after merge` row; no `memory:` line adds a pending check for one
- **Trigger:** after 3 /ship runs of specs with an `after merge` row
- **Status:** decided

## Evidence
- 2026-12-13: read `docs/superpowers/followups/` and auto-memory for the first 3 runs with an `after merge` row (#93 row 7, #96 rows 9-10, #97 row 4): each row has its entry and the memory notes say `tracked in docs/superpowers/followups/...`. Outside the window, #104 (bench-check-levels row 4, `on 2026-12-14`) got no entry and its pending check sits in auto-memory. Verdict: met.

## Decision
2026-12-13: keep: the 3 measured runs wrote ledger entries, not memory notes.
