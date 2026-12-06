# Follow-up: On the first real coordinator batch after the merge with at least 2 children: every child that reported `needs-user` appears in a Needs you block in the coordinator's next message; every done child is archived with `verify-clean` exit 0 recorded; exactly one PR to `main` for the batch

- **Spec:** docs/superpowers/specs/2026-12-05-coordinator-playbook-design.md
- **Row:** 6
- **Check:** measure
- **Command:** the coordinator's transcript and `gh pr list --state all --base main --json headRefName` in that repo, filtered to `integration/<batch>`
- **Pass:** all three hold
- **Trigger:** on 2026-12-13
- **Status:** open

## Evidence

## Decision
