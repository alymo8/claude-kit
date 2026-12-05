# Follow-up: On `main` after the merge, the lean `/ship` entry is listed by `--due`

- **Spec:** docs/superpowers/specs/2026-12-04-followup-ledger-design.md
- **Row:** 6
- **Check:** test
- **Command:** `python plugin/scripts/followups.py --due`
- **Pass:** `--due` output names `2026-10-20-lean-ship-orchestrator-1.md`
- **Trigger:** on 2026-12-05
- **Status:** decided

## Evidence

- 2026-12-05: ran `python plugin/scripts/followups.py --due` on `main` at bff3fe0: it lists `2026-10-20-lean-ship-orchestrator-1.md`. Verdict: met.

## Decision

2026-12-05: keep: the ledger surfaced its first due entry as designed.
