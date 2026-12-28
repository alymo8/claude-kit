# ADR 0079: Before/after evidence before each merge

- **Status:** accepted; amended by [ADR 0080](0080-quieter-chain.md) (a visible-only change can wait for the release instead)
- **Date:** 2026-12-29

## Context

ADR 0076 lets `ship` merge without a question, so the user saw what changed
only by reading a PR. They asked for evidence in the chat before a merge, such
as a before and after of a UI change on a page they can look at.

## Decision

- **`ship` gets an Evidence step** between green CI and the merge, for every
  change. A UI change shows the same screens from `origin/main` and from the
  branch, at the same size and with the same seed data. Any other change shows
  the same command or API call twice, or the new tests failing on
  `origin/main` and passing on the branch.
- **One page, built by a script.** `skills/ship/scripts/evidence.py` puts the
  captures side by side in one self-contained HTML file. For a
  command it makes both captures itself, in a temporary worktree of
  `origin/main` and on the branch: one call, and nobody retypes the output. It refuses screens of
  different sizes, an empty or unreadable capture, a missing one without its
  reason, and a page that does not say what was not checked. The rules it enforces need no words in the
  skill, which kept the word budget unchanged.
- **The page stays private.** It is a private artifact where the agent can
  publish one, else a local file under `.agent-kit/evidence/`. The script
  refuses to build when git would track the page or a capture. Neither the page nor its link goes in a PR.
- **Evidence goes up the chain** as an `Evidence:` line in the report that
  `coordinate` and `parallel` share.
- **Only what matters waits for the user's yes.** The user decided on
  2026-12-29: "Approve only what matters: you get evidence for every merge.
  Only changes that users see, or that touch data, permissions or money, wait
  for your yes." Every other merge goes ahead once its evidence is shown.
- **That rule is one line** in `ship`'s Merge step. The files an agent loads
  point to it and do not repeat it.

### How a yes fits the session chain

ADR 0076 says a relayed message is not the user's approval for an irreversible
step or a permission prompt. A squash-merge to `main` is neither: a later
commit can undo it. So the user's own words, naming the PR and quoted word for
word down the chain, release a merge that waits. Three limits hold:

- No session gives the yes itself, and "the user is fine with it" is not a
  quote.
- A merge whose effect cannot be undone (deleting live data, say) stays an
  irreversible step: the user answers in the session that waits for it.
- The yes covers the change the evidence showed. The stop marker
  names the commit it showed. After a merge conflict or a change to what was
  shown, `ship` captures and asks again; a clean update from `main` that
  leaves it alone does not cancel the yes.

A headless child cannot wait. It ends with a stop marker, the coordinator adds
the user's quote to the marker, and the next run reads it and merges.

## Consequences

- Amends [ADR 0076](0076-session-chain.md): its standing approval no longer
  covers a merge that users see or that touches data, permissions or money, and
  covers any other only after its evidence was shown. The yes for a merge that
  waits may be the user's relayed quote.
- A `parallel` batch pauses at a waiting merge: briefs that depend on it start
  after the user's yes.
- Every `ship` run costs one more capture on `origin/main`. The first version,
  with captures made by hand, took 1.37 times as long in the quick harness check
  (limit 1.20), so the script took over running both sides.
- The bench's sandbox note now forbids publishing: its headless runs had put
  sample pages in the user's account.
- Tests check the script and the text; whether an agent takes honest captures
  is only visible on the page.
