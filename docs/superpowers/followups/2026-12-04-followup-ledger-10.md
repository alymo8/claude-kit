# Follow-up: Over the next 3 `/ship` runs of specs with an `after merge` row, every such row gets a ledger entry and no new pending note for it lands in auto-memory

- **Spec:** docs/superpowers/specs/2026-12-04-followup-ledger-design.md
- **Row:** 10
- **Check:** manual
- **Command:** Read `docs/superpowers/followups/` and the PR bodies of those runs, and the `memory:` lines of their Learnings summaries
- **Pass:** 3 of 3 runs: one entry per `after merge` row; no `memory:` line adds a pending check for one
- **Trigger:** after 3 /ship runs of specs with an `after merge` row
- **Status:** open

## Evidence

## Decision
