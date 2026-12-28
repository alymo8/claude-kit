# Versions to pick from

Build two or three working versions of one UI change, show them on one page,
ship the one the user picks. `ship`'s rules hold throughout.

Only when the user asks for options or versions, or accepts `spec`'s offer.
Never for a small or already decided change. Say in one line that each version
costs about one more build. Make two by default, three only for a third real
direction.

1. **Shared part.** On `feat/<slug>`, add one line per version (A, B, C) to
   the brief: how it differs in layout, flow or what comes first, never only
   in colour or wording. Commit it with the seed data and the tests every
   version must pass.
2. **Build.** Per version, `git worktree add .worktrees/<slug>-a -b
   versions/<slug>-a feat/<slug>`; if that name exists, it is not yours: take
   another. List what you create in the main checkout's
   `.agent-kit/versions/<slug>.md`. Give each its own port and its own copy of
   the data, seeded the same. Build each as in `ship` step 2, in parallel
   where your agent can, until the full suite passes; commit. Never push these
   branches.
3. **Page.** Capture today's screens and the same screens of every version as
   in `ship` step 5 (one size, seed or test data) and build one page with
   `scripts/evidence.py` (`--help` shows `versions`). Each trade-off is one
   line and names any effect on data, permissions or money.
4. **Ask.** Send the link, a line per version, your recommendation, and:
   "Reply A, B or C, describe a mix, or say none. A letter is also your yes to
   merging that version as shown. The others (<branches>) will be deleted."
   Offer to open one to try. Put the page and each version's commit in the
   stop marker and stop with `Status: needs-user`. Without an answer, keep
   everything.
5. **Ship the pick.** Only the user's own words count, as in `ship` step 6.
   `git merge --ff-only versions/<slug>-<letter>` into `feat/<slug>`, then
   `ship` from step 3. If step 5's new captures differ visibly from the
   picked ones, or the effect on data, permissions or money changed, show the
   new page and ask again. A mix always needs its own yes: build it on
   `feat/<slug>`, then show it.
6. **Clean up** after the merge, the green PR with `--pr-only`, or a "none".
   Delete only the branches and worktrees in your list, with nothing
   uncommitted and the tip at the commit in the stop marker; else ask. Report
   each deleted commit: `git branch <name> <commit>` restores it for about two
   weeks.
