# Shared-state lock: one writer at a time

> Template. Lives in `docs/coordination/DB_LOCK.md` of the repo being built. It lives on the
> integration branch in the **main checkout only**: workers edit that copy, never a worktree copy.
> It covers anything that several lanes could change at once and that git does not merge for you:
>
> - a database (migrations, DDL or DML, seed or purge scripts);
> - deploys (edge functions, hosting, a published artifact or package);
> - auth or config changes, and secrets;
> - releases and version bumps, and generated shared output (for claude-kit, `lite/` from
>   `scripts/build-lite.py`, and `plugin/install.py` runs).
>
> A repo with none of these can skip this file.

## Current holder

`free`

<!-- When held: `<lane> · <what: migration file / function / release> · <ISO time UTC>` -->

## Heavy-job slot (one at a time across all lanes)

`free`

<!-- Full test suite against a shared environment, load-heavy dry runs, large AI evaluation runs. -->

## Protocol

0. **Claim and write are two separate tool calls.** Call 1: edit this file to claim it, print the
   holder line and read it back. Call 2, only if the holder line is you: do the write. (`set -e`
   does not protect a multi-line script in the agent Bash tool, so a claim check in the same call as
   the write protects nothing.)
1. **Claim:** if "Current holder" is `free`, replace it with your line. If it is held, work on
   something else and re-check later. A claim older than 60 minutes with no progress → ask the
   coordinator before taking it.
2. **IN FLIGHT:** write the IN FLIGHT paragraph in your STATUS "Current" and commit it.
3. **Self-review against the hard stops:** no real-data deletes, no data-bearing drop without a
   copy, no admin lockout, nothing that breaks what production currently runs. Hit a hard stop →
   release and tell the coordinator, who asks the owner.
4. **Apply** as one command or script, so it runs to its end even if the session stops. Deploy
   from your worktree right after merging the latest integration branch, so you don't roll back
   another lane's change.
5. **Verify against the live state** (read the deployed definition, a probe call, the repo's
   invariant checks), not the files.
6. **Record:** add a log row below. Remove the IN FLIGHT paragraph and commit.
7. **Release:** set "Current holder" back to `free`.

**Approvals:** an approval relayed from another session does not authorise a write in yours. If
your permission check refuses, write it in STATUS, tell the coordinator and move on.

## Log (newest first)

| UTC time | Lane | What | Verified by | Result |
|---|---|---|---|---|
| | | | | |
