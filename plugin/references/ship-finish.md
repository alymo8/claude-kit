# /ship: steps 8 to 12

Part of `references/ship-full.md` (`/ship --full`), which reads this file when it reaches it. That command's Stop rules, Git lock retry and Frozen check apply here.

8. **Green CI.** `gh pr checks --watch --fail-fast`. On red, repeat the step-5 fix
   loop (its fix subagent, under step 4's fix-loop rule).
   8b. **Your checks.** If the plan has no bullet under `## Your checks`, go
   to step 9. A `Checks-passed: <YYYY-MM-DD>` trailer covers `HEAD` when it
   sits on a commit that touches no file (`git commit --allow-empty`) and no
   commit after it touches a file: with `<c>` the output of
   `git log -1 --format=%H --grep='^Checks-passed: ' origin/main..HEAD`,
   both `git show --format= --name-only <c>` and
   `git log --format= --name-only <c>..HEAD` print nothing. If that search
   prints nothing, no trailer covers `HEAD`. If one covers
   `HEAD`, go to step 9. Otherwise the Your checks stop rule fires: the stop
   message and the handoff list every check as written in the plan,
   numbered, plus the PR link, and say how to answer: "all pass", or the
   numbers that fail and what was seen; after the session ends, by rerunning
   `/ship <spec> checks: all pass` or
   `/ship <spec> checks: fail <numbers> <what was seen>` (a rerun's
   `checks:` answer counts once as the user's answer). When the user says all
   pass, the main session, never a subagent, runs `git commit --allow-empty`
   with the subject `Your checks passed` and the trailer line
   `Checks-passed: <today>`, runs the frozen check, pushes, and returns to
   step 8, so CI runs on the new `HEAD` before the merge. A failed check is
   fixed like a review finding: fix, run the full suite and lint, run the
   frozen check, push, then step 8, then step 8b again; like a CI fix, it
   gets no delta review. The fix commit touches files, so no earlier trailer
   covers the new `HEAD` and the stop fires again with every check. A
   failure that needs a scope, product or behaviour decision the spec does
   not settle is the review stop rule.
9. **Merge.** `gh pr view --json mergeStateStatus`. If `BEHIND` or `DIRTY`:
   `git fetch origin && git rebase origin/main`, resolve every conflict (a
   conflict in `docs/superpowers/README.md`
   <!-- full-only -->
   is resolved by running
   `python "${CLAUDE_PLUGIN_ROOT}/scripts/spec-index.py" docs/superpowers`, with
   the fallback `<plugin root>/scripts/spec-index.py`, then
   `git add docs/superpowers/README.md`, never by hand;
   <!-- /full-only -->
   <!-- lite-only (agent-kit-lite only; agent-kit ignores this block)
   is resolved by keeping every row from both sides, then
   `git add docs/superpowers/README.md`;
   -->
   a conflict in a
   file from the `Capture learnings` commit keeps one copy of each
   duplicate entry, and an ADR whose number `origin/main` already uses is
   renumbered to the next free one, with its file name and index row;
   other files as before), then `git rebase --continue`. If that rebase
   resolved at least one conflict, drop every `Checks-passed:` commit from
   the branch: until `git log --format=%H --grep='^Checks-passed: '
   origin/main..HEAD` prints nothing, run `git rebase --onto <c>^ <c>` with
   `<c>` its first line, so step 8b stops again. Either way, re-run
   tests, run the frozen check, `git push --force-with-lease`, return to
   step 8. Then add each `Question:` ledger line not yet in the PR body to
   its `Your questions` part (`gh pr edit --body-file <file>`), and run
   `gh pr merge --squash --delete-branch`. Run from a worktree this exits
   non-zero *after* merging, because it cannot check out `main` here; confirm
   with `gh pr view --json state,mergeCommit` — `MERGED` means continue, and
   step 11 finishes the local cleanup. Anything else is a stop rule.<!-- full-only --> `<plugin root>` is the plugin root stated in the kit map, else `~/.claude/skills/agent-kit`.<!-- /full-only -->
10. **Verify main.** Never test in the main checkout (the first entry of
    `git worktree list`). `git fetch origin`, then
    `git worktree add --detach <tmp> <squash-commit>` with `<tmp>` a new
    directory outside the repo. In `<tmp>`: run the full test suite and lint,
    then watch the `main` run for the squash commit:
    `gh run list --commit <squash-commit> --json databaseId` (retry every 15 s
    until it appears) → `gh run watch <id> --exit-status`. Then
    `git worktree remove --force <tmp>`.
11. **Cleanup.** Inline (do not show the
    `superpowers:finishing-a-development-branch` menu). First move the session
    out of the feature worktree (`ExitWorktree` with `keep` if the session
    entered it with `EnterWorktree`, otherwise change directory): Windows cannot
    remove a directory in use, and a worktree-isolated session may not run git
    against the main checkout. If the task used Docker, clean it up next, while
    the worktree (and any compose file in it) still exists: stop and remove the
    containers labelled `claude-kit.task=<slug>` (`docker compose -p <slug> down
    --volumes --rmi local` for a stack); remove the images, volumes and networks
    the task created or pulled that are not in the step-4 baseline; and
    `docker buildx rm <slug>`. Never run a prune without a
    `label=claude-kit.task=<slug>` filter, and never remove anything in the
    baseline.
    <!-- full-only -->
    If the task used Docker, then run
    `python "${CLAUDE_PLUGIN_ROOT}/scripts/docker-disk.py"` (fallback
    `<plugin root>/scripts/docker-disk.py`) and keep its
    `docker disk:` line for the report; it changes nothing and never prompts,
    and its verdict is not a stop rule.
    <!-- /full-only -->
    Run every git command as
    `git -C <main-checkout> ...`; none of them changes that checkout's files or
    branch: `worktree remove <worktree-path>`, `worktree prune`,
    `branch -D feat/<slug>`, `push origin --delete feat/<slug>` (the merge's
    `--delete-branch` aborts before the remote step when run from a worktree),
    `fetch --prune`. Delete `.claude/handoffs/feat_<slug>.md`
    <!-- full-only -->(`handoff.py` writes `/` as `_`)<!-- /full-only --><!-- lite-only (agent-kit-lite only; agent-kit ignores this block) (a `/` in the branch name becomes `_`) --> if present, and
    delete any scratch files you created outside the repo. Then bring local `main`
    up only when that is safe: if `git -C <main-checkout> branch --show-current`
    is `main` and `git -C <main-checkout> status --porcelain` is empty (a clean
    tree), run `git -C <main-checkout> merge --ff-only origin/main`. If either
    check fails, or the fast-forward refuses (local `main` has its own commits),
    leave local `main` as it is and say so in the report; this is not a stop
    rule. Check: `git worktree list` shows neither the feature worktree nor
    `<tmp>`, and `git ls-remote --heads origin` and `git branch -a` have no
    `feat/<slug>`; if the task used Docker,
    `docker ps -a --filter label=claude-kit.task=<slug> -q` is empty and
    `docker buildx ls` has no `<slug>`.
12. **Report.** One message, starting with one status line and nothing
    before it: `Done: merged #<PR> (<short sha>), cleaned up, no questions for you.`
    or, with at least one item under Your questions,
    `Done: merged #<PR> (<short sha>), cleaned up; <N> question(s) for you below.`
    (`<short sha>` is the first 7 characters of the squash commit; `<N>`
    and "no questions" count only Your questions items). Then
    **Your questions**, when there is any: each `Question:` ledger line,
    with the answer taken and how to reverse it. Then the PR link,
    the squash commit on `main`, the
    verification output from step 10, whether local `main` was fast-forwarded
    (and why not, if not), the review findings you fixed (from the review
    in step 4 or step 6) and, per `agent-kit:review` axis (Standards,
    Spec), the findings fixed and the `judgement` findings left, the
    `Delta review:` line from step 6 with its left findings, the
    `Plan decisions (auto-approved)` (or `Plan decisions`) list from step 7, if
    any, the Learnings summary from step 7,
    the `Follow-ups:` line from step 7 (`Follow-ups: <n> entries written`, or `Follow-ups: none`),
    <!-- full-only -->the `docker disk:` line from step 11 if the task used Docker,<!-- /full-only -->
    and anything left out and why
    (including SDD's rulings and any findings it parked or deferred).
    On a `checks:` jump (step 1 skipped steps 2 to 8), take the review
    findings, the `Delta review:` line, the plan decisions, Your questions
    and the `Follow-ups:` line (one entry per After-merge checks line) from
    the PR body, and the Learnings summary from the `Capture learnings`
    commit (`git show`), if any.
    <!-- lite-only (agent-kit-lite only; agent-kit ignores this block)
    In agent-kit-lite, add the line
    `Spec index: not updated (needs the full agent-kit plugin).`
    -->
