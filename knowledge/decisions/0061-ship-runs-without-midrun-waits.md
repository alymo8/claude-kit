# ADR 0061: /ship runs without mid-run waits

- **Status:** superseded by 0074 (was: accepted)
- **Date:** 2026-12-01

## Context

The 2026-11-28 `/ship` run waited 5.5 h and 4.5 h on plan steps that needed the
user (approving a generated icon, a sign-in for a manual check), though
`ship.md` already said not to ask. In 3 of the last 4 runs the user also asked
whether the run had finished.

## Decision

The D-numbers are the spec's
([2026-12-01-ship-without-midrun-waits-design.md](../../docs/superpowers/specs/2026-12-01-ship-without-midrun-waits-design.md));
only the decisions recorded here are listed.

- **D1: one stop just before the merge for every user-only check.** Rejected:
  merging first and listing the checks afterwards, which lets an unchecked
  change reach `main`.
- **D3: build-time choices are an `open-what` finding under spec-gate check
  10.** Rejected: a seventh blocking class, since ADR 0020's tests pin six.
- **The `No step waits for the user` plan convention, with D6, its P12
  phrase-list lint.** Rejected: fuzzy matching, which flags legitimate text; a
  step that must hold a phrase quotes it in a code span.
- **D4: the `Checks-passed:` empty-commit trailer**, valid while no later commit
  touches a file, after the `Frozen-change-approved:` pattern. Rejected: a line
  in the plan, which changes its hash and fails the plan gate record check.
- **D5: open questions take the recommended reversible answer**, recorded as a
  `Question:` ledger line and listed under Your questions. Rejected: stopping;
  leaving the work undone.
- **D7: the `checks: all pass | fail <n> <seen>` rerun argument**, which jumps
  to step 8b with an open PR and green CI. Rejected: asking again at step 8b;
  reading the answer from the handoff.
- Every `/ship` and `/ship-fast` final message opens with a `Done:`, `Ready:`
  or `Stopped:` status line.

## Consequences

A run needing user checks still pauses, but once, at the end, with every check
in one list. `/ship-many` children that reach the stop end as `stopped`, with no
runner change. P12 misses rephrasings (the gates' reviewers still read every
step): so that the plan gate's reviewer does, its rubric gains check 8, which
makes a task step that needs the user, or a user-only success criterion
missing from `## Your checks`, a blocking finding, and `/ship`'s step 3
plan-writing prompt tells the plan writer to put such checks there. `ship.md`'s size budget in `tests/test_ship_command.py` moves from 18,500
to 19,800 bytes, under the 20,000 compaction limit.
