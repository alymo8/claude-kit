# Versions to pick from

Build two or three working versions of one UI change, show them on one page,
ship the one the user picks. `ship`'s rules hold throughout.

Only when the user or the brief asks for options or versions, or the user
accepts `spec`'s offer. Never for a small or already decided change. Say in one
line that each version costs about one more build. Make two by default, three
only for a third real direction.

1. **Shared part.** On `feat/<slug>`, add one line per version (A, B, C) to
   the brief (write a short one if there is none): how it differs in layout,
   flow or what comes first, never only in colour or wording. Commit it with
   the seed data and the tests every version must pass.
2. **Build.** List each branch, before you create it, in the main checkout's
   `.agent-kit/versions/<slug>.md`; one that exists but is not in your list is
   someone else's: use another name. Per version, `git worktree add
   .worktrees/<slug>-a -b versions/<slug>-a feat/<slug>`, with its own port and
   its own copy of the data, seeded the same. Build each as in `ship` step 2,
   in parallel where your agent can, until its tests pass (full suite: after
   the pick); commit. Never push these branches.
3. **Page.** Capture today's screens and the same screens of every version as
   in `ship` step 5 (one size, seed or test data), but in
   `.agent-kit/evidence/<slug>-versions/`, and build one page with
   `scripts/evidence.py` (`--help` shows `versions`). Each trade-off is one
   line and names any effect on data, permissions or money.
4. **Ask.** Send the link, a line per version, your recommendation, and:
   "Reply A, B or C, describe a mix, or say none. A letter is also your yes to
   merging that version as shown. The others (<branches>) will be deleted.
   None deletes them all." With `--pr-only`, leave out the merge sentence.
   Offer to open one to try. Put each version's commit in your list and the
   page in the stop marker, and stop with `Status: needs-user`. Without an
   answer, keep everything.
5. **Ship the pick.** Only the user's own words count, as in `ship` step 6.
   Record the pick in the brief as the only version in scope, `git merge` the
   picked branch in your list into `feat/<slug>`, then `ship` from step 3. If
   step 5's new captures differ visibly from the picked ones, or the effect on
   data, permissions or money changed, show the new page and ask again. A
   repo's release rule never skips the pick or this second look. A mix always
   needs its own yes: build it on `feat/<slug>`, then show it.
6. **Clean up** after the merge, the green PR with `--pr-only`, or a "none".
   Delete only the branches and worktrees in your list, with nothing
   uncommitted and the tip at the listed commit; else ask. First stop their
   servers, keep each commit with
   `git update-ref refs/agent-kit/versions/<slug>-a <commit>`, then delete them,
   and the list last. Report each commit: `git branch <name> <commit>` restores
   it. After a "none", ask whether `feat/<slug>` goes too.
