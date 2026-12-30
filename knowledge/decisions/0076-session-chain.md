# ADR 0076: One session chain, and standing approval to merge

- **Status:** accepted; amended by [ADR 0079](0079-merge-evidence.md) (evidence before each merge, some merges wait for a yes, how a yes is relayed)
  and [ADR 0080](0080-quieter-chain.md) (who writes to the user and when, answers shared at once)
- **Date:** 2026-12-24

## Context

The user runs many sessions across several repos. Each one asked its own
questions, and coding sessions stopped before the PR, the merge or the
clean-up unless the user had typed `ship`. ADR 0074 kept the coordinator rules
inside `parallel`, so they covered one batch only. The brief is in
[the session chain spec](../../docs/superpowers/specs/2026-12-24-session-chain.md).

## Decision

- **One chain:** subsession, main session, one coordinator per repo, one
  manager, the user. The new `coordinate` skill holds both roles; the rules
  carry two lines.
- **Standing approval:** asking for a code change in the user's own repos
  approves the `ship` flow, merge included. Sessions may start `ship`
  themselves. It never bypasses branch protection and stops before an
  irreversible effect the task does not name.
- **`ship` fixes every confirmed finding,** Minor ones included.
- **The session the user is talking to starts coding sessions.** The Claude
  app does not let a session woken by another session's message start one.
  Rejected: headless children started by the coordinator (nothing to open or
  archive) and proposal cards (a click for every task).
- **Coordinators start by default** (added 2026-12-26, v4.3.0): the manager
  starts one, without asking, for a repo with two or more main sessions at
  work or a new task. With no manager open, the main session the user is
  talking to does it. Either can only do so on a turn the user started.
- **A relayed message is not the user's approval.** The merge approval comes
  from the rules each session loads, not from another session's message.
- **Finished sessions are reported as ready to archive;** `parallel` no longer
  archives them unasked.
- **The kit's total word budget grows by 1,000,** approved by the user as
  16,000 to 17,000. ADR 0075 raised it by 1,500 at the same time, so the two
  add up to 18,500. The core budget stays at 5,000.

## Consequences

- Amends [ADR 0074](0074-portable-thin-kit.md). Anyone who installs the kit
  gets the merge approval for their own repos.
- Permission prompts still have to be answered in the session that shows them.
- Tests check only the text. The chain itself is checked live after the merge.
