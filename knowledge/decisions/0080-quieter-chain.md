# ADR 0080: A quieter chain, and one yes at release

- **Status:** accepted
- **Date:** 2026-12-29

## Context

The chain of ADR 0076 was meant to leave the user one session to talk to. A
review of one day, reported by another session and not checked here, counted
about 54 visible messages from the manager and one coordinator in 7 hours,
about 20 of them repeating one request, against 5 typed by the user. ADR 0079
then made every merge that users see wait for a yes, which adds questions in a
repo where the user approves each release anyway.

The user agreed to three changes on 2026-12-29.

## Decision

### One yes at release

- In a repo whose `AGENTS.md` or `CLAUDE.md` says that releases need the
  user's own yes, a change that is **only** visible to users merges once its
  evidence is shown. The user approves it with the rest of the release.
- A change that touches data, permissions or money still waits at its merge.
  So does any change when merging alone puts it in front of users, or when it
  is unclear whether the repo has such a release step.
- The rule stays in the one place ADR 0079 gave it, `ship`'s Merge step. How to
  ask for the release is a paragraph at the end of `ship`; it applies only when
  the user or the repo's own steps start a release, never after a merge.
- `evidence.py --release` joins the pages of the release's changes into one. It
  reads the merged PRs from git, not from a ledger that a session could forget
  to update, and refuses to leave one out: each has its evidence folder, or is
  listed on the page with the reason it has none.
- The yes covers the commit the page names. A release that cannot be undone
  needs that yes in the session that releases, not a relayed one.

### Only the manager writes to the user

- It always answers the user. Unasked, it writes for a decision, a permission
  prompt, a failure nobody below can fix or a finished release, and in one
  daily summary. A coordinator reports to the manager and takes its part when
  none is open. A session the user writes to answers there.
- **The trigger for the summary is the first wake of a new day,** if anything
  changed since the last one. Every report from a session is a wake, so no
  schedule is needed. A day on which nothing wakes the manager gets no summary, so
  work that ends on a Friday evening can be summed up on Monday.
- Rejected: a scheduled task. It runs whether or not anything happened, exists
  only in some agents, and needs the user's OK to create.
- The summary is at most ten lines. A fuller morning page was offered to the
  user separately and is not part of this.
- `parallel` messages the user when a child waits or ended without merging, not on
  every wake.

### Answers are shared at once

- The session the user answers quotes the answer to its coordinator, the
  manager and the session that asked, before it starts the work. They close the
  question everywhere it was asked. An irreversible step closes only in the
  session that waits for it.
- Before repeating a question, a session checks with the session that owns it.
- The rules carry this in one sentence, because a session that the user answers
  may never have loaded `coordinate`.

## Consequences

- Amends [ADR 0076](0076-session-chain.md): the manager no longer sends a table
  on each wake, and a finished merge reaches the user in the daily summary.
- Amends [ADR 0079](0079-merge-evidence.md): "changes that users see wait" has
  the exception above. The evidence for a merge that does not wait is shown in
  the session that ships it and linked in the summary.
- A relayed message is still not the user's approval for an irreversible step.
- The evidence lives in the main checkout's `.agent-kit/evidence/`. A change
  shipped from another machine shows up as one without evidence.
- A visible change can sit on `main` before the user has seen it. A repo opts in
  with its own line, so nothing changes for the others.
- No word budget was raised: the words were paid for in `coordinate`,
  `parallel`, `plugin/README.md` and the `audit-deep`, `docker-compact`,
  `eval-factory` and `pr-review-respond` extras.
- Tests check the text and the script. Whether the user gets fewer messages can
  only be seen in use.
