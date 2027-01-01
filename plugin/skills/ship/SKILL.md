---
name: ship
description: "Use when the user asks to ship a change, or asks for a code change in one of their own repos: a task in plain words or a brief file, or two or three working versions of a UI change to pick from. Lands it on main, asking only before a merge that must wait for a yes: worktree, test-first build, one review, PR, green CI, squash-merge, verify, clean up. --pr-only stops at a green PR."
argument-hint: "[--pr-only] <task text | brief.md>"
---

# ship

Ship what the user named: a brief file (a `*.md` path) or a task in plain
words. With no argument, take the newest `*.md` under
`docs/superpowers/specs/`. Text after a brief path is a coordinator's note.
Asking for `ship`, or for a code change in one of the user's own repos, is
the user's approval for every step below, the merge included unless step 6
makes it wait: do not ask anything else. Use `--pr-only` when the user or the repo's rules want to merge
themselves, or the repo is not the user's. Where the
brief leaves a question open, take the simplest answer that keeps the change
reversible and note it for the PR under **Questions**.

`<slug>`: the brief's file name without `.md`, a leading `YYYY-MM-DD-` and a
trailing `-design`; for plain text, the task's first five words other than
`a`, `an`, `the`, lowercased, in kebab case (`fix the login redirect bug` →
`fix-login-redirect-bug`).
`<title>`: the brief's first `# ` heading, or one line that names the task.

**Stop** only when the tests stay red after 3 fix attempts, a review finding
needs a product decision the brief does not settle, the merge is refused
(never bypass a branch protection or a required review) or waits for the
user's yes (step 6), a pick is needed (`versions.md`), or merging would do something irreversible that the task
does not name, such as deleting live data.
Then write `.agent-kit/ship-stop/<slug>.md` in the main checkout (the reason,
what you tried, the branch, the PR; add `.agent-kit/` to `.git/info/exclude`
if missing), reply `Stopped: <reason>`, and end. A later `ship` of the same
task reads it and continues from there. Never write that marker to record progress.

When the prompt has a `Coordinator:` line, a coordinator started this run:
never ask the user (send a question you would stop on, and the Report or
`Stopped:` line, to that coordinator as its note or the `coordinate` skill
says), skip the fast-forward of local `main`, and end with the
Report or `Stopped:` line.

1. **Worktree.** Without a `Coordinator:` line, tell the repo's open
   `Coordinator: <repo>` your task and the files you expect to touch; do not
   wait for a reply. When none is open, see Start work in the `coordinate`
   skill. `git fetch origin`. If a merged PR from `feat/<slug>` has
   `<title>` (`gh pr list --head feat/<slug> --state merged`), go to step 7.
   Earlier work resumes: use an existing worktree on `feat/<slug>`, else
   `git worktree add .worktrees/<slug> feat/<slug>` when the branch exists
   locally or on `origin`, else
   `git worktree add .worktrees/<slug> -b feat/<slug> origin/main`. On a
   resume, read the brief and `git log origin/main..HEAD` and continue from
   the first step not done. Commit the brief to the branch if it is not
   there. A new branch starts green: CI passed the tests on its commit, else
   run those around your change (`AGENTS.md` or `CLAUDE.md` says how). On a
   resumed one, red tests are the work to finish.
2. **Build.** For each piece of the change: write the failing test that
   defines done, make it pass, run the related tests (unsure which: the
   full suite), commit. Never weaken or delete a test to make it pass. When the
   user or the brief asks for options or versions of a UI change, follow
   this skill's `versions.md` first.
3. **Review.** Get one fresh review of `git diff origin/main...HEAD` against
   the brief or task: a subagent with no memory of this session if your
   agent has them, else a separate pass that rereads both from disk. Ask for
   bugs, mismatches with the brief and missing tests, each rated Critical,
   Important or Minor. Fix every finding you can confirm, Minor ones included,
   add one line to `AGENTS.md` or `knowledge/` for any non-obvious gotcha you
   hit, run the related tests, commit. A finding you reject, or one outside the
   task, goes in the PR body with the reason.
4. **PR.** `git fetch origin`, `git merge origin/main` (never rebase),
   `git push -u origin feat/<slug>`, then `gh pr create` titled `<title>`.
   Body: what changed, how it was verified, **Questions**, findings left;
   with `--pr-only`, also the checks the brief marks as after merge.
   **Full run**, once, on the commit to merge: `gh pr checks --watch`;
   on red, fix, push, repeat. With no CI that runs the tests (none set up, not
   just none reported yet), run the full suite locally and comment
   `Full run: <commit>` on the PR.
5. **Evidence.** `git fetch origin`; if `HEAD` lacks `origin/main`, merge it, push
   and repeat the full run. Then capture the same thing twice, from `origin/main`
   and from the branch:
   - UI change: the same screens (the changed ones, four at most), at the
     same window size with the same seed data. Use a detached temporary
     worktree, then remove it and stop what you started.
   - Any other: a command or API call, or the new tests failing on
     `origin/main` and passing on the branch. The script runs both sides.

   Use seed or test data, never real customer or patient data or secrets.
   Never mock or retype a capture; if one is impossible, say why. Save them in
   the main checkout's `.agent-kit/evidence/<slug>/` and build the page with
   this skill's `python scripts/evidence.py` (see `--help`). Publish it as a
   private artifact if your agent can. Never commit the page or captures, or
   put them or the link in a PR. In the chat, say in two or three lines what
   changed and what was not checked, then `Evidence: <link or file path>`;
   repeat that line in the report. A resume repeats this step unless the stop
   marker names the commit at `HEAD`. With `--pr-only`, go to step 8.
6. **Merge.** **Merges that wait for the user's yes:** changes that users see,
   or that touch data, permissions or money. Every other merge goes ahead. So
   does a change that is only visible to users, in a repo whose `AGENTS.md` or
   `CLAUDE.md` says that releases need the user's own yes, unless merging alone
   puts it in front of them. If any of this is unclear, it waits. For one that
   waits, add the evidence link and the commit it shows to the stop marker and
   stop with `Status: needs-user`. Only the user's own yes to this
   PR counts, given here, or quoted word for word by the session above or in
   the stop marker; a pick under `versions.md` is one. If `origin/main` moved,
   update as in step 5; after a conflict or a change to what the evidence shows, capture and ask again.

   Merge only a `HEAD` that passed the full run. From the main checkout, never
   the worktree, `gh pr merge --squash --delete-branch` and confirm `MERGED` with
   `gh pr view --json state`.
7. **Verify and clean up.** `git fetch origin`. `main` is tested if the
   merged PR's head passed the full run and
   `git diff --quiet <that head> origin/main` succeeds. Otherwise wait for green
   CI on `main` if it runs the tests there, else run the suite in a detached
   temporary worktree of `origin/main` outside the repo, then remove it.
   Remove the feature worktree, `git worktree prune`, delete `feat/<slug>`
   locally and on `origin`, delete the stop marker if present, and
   fast-forward local `main` if it is checked out and clean. Clean up anything
   else the task created (containers, images, volumes: only those it
   labelled), but keep the evidence. If `.agent-kit/versions/<slug>.md` exists,
   finish with the last step of `versions.md`. For each check the brief marks as
   after merge, open a GitHub issue that names the check, with the label
   `after-merge-check` (create it if missing) and a line `Due: YYYY-MM-DD` (for
   an event, the day to look for it).
8. **Report.** Start with `Done: merged #<PR> (<short sha>)` (or
   `Done: PR #<PR> is green` with `--pr-only`), then the questions you
   answered yourself, a visible change that waits for the release, the findings left, the full run's commit,
   any issue opened and any gotcha recorded. End a merged run with
   `Ready to archive.` Report to the coordinator when there is one (not the
   headless runner), its `Status:` lines first.

**Release.** Only when the user or the repo's own steps start one, never as
part of a merge, in a repo that wants the user's yes to it: `python
scripts/evidence.py --release` (see `--help`) makes one page of every PR
merged since the last release and refuses to leave one out. Ask the user once.
The yes covers the commit the page names; a release that cannot be undone needs
it in this session. On a no, fix forward and ask again.
