# ADR 0066: In a batch of sessions, the session that started the others coordinates them and alone talks to the user

- **Status:** accepted; amended by 0074
- **Date:** 2026-12-04

Amended by [ADR 0069](0069-coordinator-playbook.md): coordinators follow the coordinator playbook (status table, Needs-you briefs, archive and verify, one integration branch).

## Context

When one session starts others (lanes, `/ship-many` children, separate sessions), each could ask the user its own questions, multiplying interruptions. The design is in [the parallel mode spec](../../docs/superpowers/specs/2026-12-04-parallel-mode-design.md); the mechanism is in [ADR 0065](0065-parallel-mode.md).

## Decision

- **The session that started the others is their coordinator and the only one that talks to the user.**
- **Children report results, questions and blockers to it** and carry on with the recommended reversible answer.
- **Sessions started as separate sessions get Remote Control off** where the agent has it (not Agent Teams teammates or headless children).
- **Kit-wide, lite included**, in `plugin/rules.md`'s "Coordinating sessions" section.

## Consequences

- Checked by a structure test only, since `claude plugin eval` cannot start sessions or message a parent.
