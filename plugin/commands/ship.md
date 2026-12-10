---
description: "Use after a spec is approved to land it on main without further check-ins: build test-first, one review, PR, green CI, squash-merge, verify, clean up"
argument-hint: "[--full] [path-to-spec.md] [checks: all pass | fail <n> <seen> (with --full)]"
disable-model-invocation: true
---

If `$ARGUMENTS` starts with `--full`, follow
`${CLAUDE_PLUGIN_ROOT}/references/ship-full.md` instead and ignore the rest
of this file: the gated pipeline (spec and plan gates, subagent
implementation, two-axis review, capture-learnings), for changes where those
are worth the extra time.

<!-- full-only -->
Where `${CLAUDE_PLUGIN_ROOT}` is not expanded, use the plugin root stated in the kit map, else `~/.claude/skills/agent-kit`, in its place.
<!-- /full-only -->
<!-- lite-only (agent-kit-lite only; agent-kit ignores this block)
Where `${CLAUDE_PLUGIN_ROOT}` is not expanded, use the plugin root in its place:
the folder one level above the `commands/` folder that holds this command.
-->

Ship the spec named by `$ARGUMENTS` (if empty: the newest `*.md` under
`docs/superpowers/specs/`). Invoking `/ship` is the user's approval for every
step below, the merge included: do not ask anything. Where the spec leaves a
question open, take the simplest answer that keeps the change reversible,
note it for the PR body under **Questions**, and continue.

**Stop** only when the tests stay red after 3 fix attempts, a review finding
needs a product decision the spec does not settle, or `gh pr merge` refuses.
Then reply `Stopped: <reason>` with what you tried, and end.

`<slug>` is the spec's file name without `.md`, a leading `YYYY-MM-DD-` and
a trailing `-design`.

1. **Worktree.** `git fetch origin`, then
   `git worktree add .worktrees/<slug> -b feat/<slug> origin/main` and work
   there. If the spec is not on `origin/main`, copy it in and commit it. Run
   the test suite from `CLAUDE.md`; it must be green before you change
   anything.
2. **Build.** List the tasks the spec needs. For each: write the failing
   test, make it pass, run the full suite, commit. Work in this session;
   the spec is the plan.
3. **Review.** Dispatch one fresh-context reviewer subagent with the spec
   path and `git diff origin/main...HEAD`: ask for bugs, spec mismatches and
   missing tests, each rated Critical, Important or Minor. Fix every
   Critical and Important finding you can verify, run the suite, commit.
   Minor findings go in the PR body.
4. **PR.** `git push -u origin feat/<slug>`, then
   `gh pr create --title '<spec title>' --body-file <file>`. The title is
   the spec's first `# ` heading. The body: what changed, how it was
   verified, **Questions**, findings left. Then `gh pr checks --watch`; on
   red, fix, push, repeat.
5. **Merge.** `gh pr merge --squash --delete-branch`, then confirm `MERGED`
   with `gh pr view --json state,mergeCommit` (the command may print an
   error after merging when run from a worktree).
6. **Verify and clean up.** `git fetch origin`; in a detached temporary
   worktree of `origin/main` outside the repo, run the suite, then remove
   it. Leave the feature worktree, then remove it, `git worktree prune`,
   delete `feat/<slug>` locally and on `origin`, and fast-forward local
   `main` to `origin/main` if it is checked out and clean.
7. **Report.** Start with `Done: merged #<PR> (<short sha>)`, then the
   questions you answered yourself, the findings left, and the suite result
   on `main`.
