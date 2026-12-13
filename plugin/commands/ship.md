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

Ship the spec named by the first token of `$ARGUMENTS` (if empty: the
newest `*.md` under `docs/superpowers/specs/`); any text after it is a
coordinator's brief. Invoking `/ship` is the user's approval for every
step below, the merge included: do not ask anything. Where the spec leaves a
question open, take the simplest answer that keeps the change reversible,
note it for the PR body under **Questions**, and continue.

**Stop** only when the tests stay red after 3 fix attempts, a review finding
needs a product decision the spec does not settle, or `gh pr merge` refuses.
Then write `.claude/ship-stop/<slug>.md` in the main checkout (the reason,
what you tried, the branch, the PR; add `.claude/ship-stop/` to
`.git/info/exclude` if missing), reply `Stopped: <reason>` with what you
tried, and end. A later `/ship` of the same spec continues from there.
Write that marker only then, never to record progress or a time limit.

When the prompt or system prompt has a `Coordinator:` line, a coordinator
started this run: never ask the user (a question you would stop on goes to
the coordinator, as its brief says), skip step 6's fast-forward of local
`main`, and end your last message as the brief says, with the Report or
`Stopped:` line.

`<slug>` is the spec's file name without `.md`, a leading `YYYY-MM-DD-` and
a trailing `-design`.

1. **Worktree.** `git fetch origin`. If
   `gh pr list --head feat/<slug> --state merged --json title` lists a PR
   titled with the spec's first `# ` heading, go to step 6.
   Resume when there is earlier work: a worktree on `feat/<slug>` exists: work there; else `feat/<slug>`
   exists locally or on `origin`: `git worktree add .worktrees/<slug>
   feat/<slug>`; else `git worktree add .worktrees/<slug> -b feat/<slug>
   origin/main`. On a resume, read the spec and
   `git log origin/main..HEAD`, and carry on from the first step not done
   (an open PR: step 4's CI wait). If the spec is not
   on the branch, copy it in and commit it. Run the test suite from
   `CLAUDE.md`. On a new branch it must be green before you change
   anything; on a resumed one, red tests are the work to finish.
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
5. **Merge.** Other runs may have merged meanwhile: `git fetch origin`; if
   `origin/main` is not an ancestor of `HEAD`, `git merge origin/main`
   (never rebase), run the suite, push and wait for green CI again (a
   conflict or red suite counts toward the 3 fix attempts). Then
   `gh pr merge --squash --delete-branch`, and confirm `MERGED`
   with `gh pr view --json state,mergeCommit` (the command may print an
   error after merging when run from a worktree).
6. **Verify and clean up.** `git fetch origin`; in a detached temporary
   worktree of `origin/main` outside the repo, run the suite, then remove
   it. Leave the feature worktree, then remove it, `git worktree prune`,
   delete `feat/<slug>` locally and on `origin`, delete
   `.claude/ship-stop/<slug>.md` in the main checkout if present, and
   fast-forward local
   `main` to `origin/main` if it is checked out and clean.
7. **Report.** Start with `Done: merged #<PR> (<short sha>)`, then the
   questions you answered yourself, the findings left, and the suite result
   on `main`.
