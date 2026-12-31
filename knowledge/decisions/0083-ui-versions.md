# ADR 0083: Pick a UI change from working versions

- **Status:** accepted
- **Date:** 2026-12-29

## Context

The user decides better by looking at working results than by answering design
questions up front (backlog entry 3). [ADR 0079](0079-merge-evidence.md) gave
`ship` a before/after page and made merges that users see wait for a yes. The
brief is in
[the UI versions spec](../../docs/superpowers/specs/2026-12-29-ui-versions.md).

## Decision

- **`ship` builds two or three versions** when the user asks for options or
  versions of a UI change. The procedure is `skills/ship/versions.md`, which
  only such a run reads, so every other `ship` run pays one sentence. Rejected:
  a new skill, which would repeat most of `ship`, and putting it in `spec`,
  which ends before anything is built.
- **Offered only by `spec`,** for a large UI choice the user has to see to
  decide, with the cost named. Each version costs about one more build.
- **Each version is isolated:** its own local branch, worktree, port and data
  copy, from one commit that holds the shared tests and seed data. The branches
  are never pushed.
- **One page, same script.** `evidence.py` takes `versions` and shows today's
  screen next to each. It refuses screens of different sizes, a version without
  its one-line trade-off, a page without a recommendation, and versions that
  look the same on every screen. The page itself says that the versions not
  picked will be deleted.
- **A letter is also the yes to the merge,** for that version as shown. `ship`
  captures again before the merge; a visible difference, or a new effect on
  data, permissions or money, needs a new yes. So does a mix, which nobody has
  seen yet.
- **A repo's release rule does not skip the pick.** Under
  [ADR 0080](0080-quieter-chain.md) a visible-only change may merge there
  without a yes. Choosing between versions is the user's own decision, so the
  pick, and the second look after a visible change, are still asked.
- **The versions not picked are deleted after the merge,** not right after the
  pick, so the user can still change their mind while `ship` runs. Only
  branches and worktrees this run listed go, and only at the commit it
  recorded.
- **The run's list lives in `.agent-kit/versions/<slug>.md`,** not in the stop
  marker, which `ship` rewrites and deletes. A resumed run uses it to know its
  own branches, and `ship`'s clean-up to notice versions left behind.

### Why a relayed pick may delete branches

ADR 0076 does not accept a relayed message for an irreversible step. This one
can be undone: before a branch goes, its commit is kept under a local
`refs/agent-kit/versions/` ref, which git never prunes, and the report names it.
Relying on git's own grace period was rejected: it counts from the age of the
commit, so a late pick could lose the work at once. The question names the
branches, so the user's quoted answer covers them.

## Consequences

- Amends [ADR 0079](0079-merge-evidence.md): a yes may come before the PR
  exists, as a pick.
- A run with versions costs two or three builds and one stop for the user.
- Review happens after the pick, on one version. A finding that changes the
  screen costs a second look.
- The cap on the plugin's total instruction text goes from 18,500 to 19,150
  words, approved by the user on 2026-12-29. Most of the increase is
  `versions.md`. The core cap stays at 5,000.
- Tests check the page and the text. Whether two versions differ in a way that
  matters is only visible on the page.
