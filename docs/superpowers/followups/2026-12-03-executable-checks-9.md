# Follow-up: The next 3 specs written after the merge use the table, and `/ship` runs the `eval` rows of the next 3 specs that have one without a wiring stop

- **Spec:** docs/superpowers/specs/2026-12-03-executable-checks-design.md
- **Row:** 9
- **Check:** manual
- **Command:** Read the next 3 specs' Success criteria, and the `/ship` ledgers of the next 3 specs with a `before merge` `eval` row
- **Pass:** 3 of 3 lint clean under `L7-table`; no ledger has a `Stopped: eval rows could not run` line; every `before merge` eval row has an `Eval-passed:` line, or a fix-loop attempt after exit 1
- **Trigger:** after 3 /ship runs of specs with a `before merge` eval row
- **Status:** open

## Evidence

## Decision
