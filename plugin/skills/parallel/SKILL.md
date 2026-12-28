---
name: parallel
description: "Use when the user asks to ship several briefs at once, or one goal split into parts. This session coordinates: each brief ships through its own child ship to its own squash-merge, in waves of briefs that touch disjoint files."
argument-hint: "<goal text | brief.md [brief.md ...]> [--headless] [--max N] [--minutes N] [--dry-run]"
disable-model-invocation: true
---

# parallel

You coordinate. Each brief ships through its own child `ship`, and you plan
the waves, start the children, hear them and report. Asking for `parallel`
approves every child's `ship`, merges included unless `ship` makes one wait. With goal text, the only
stop for the user is the approval of the split.

Flags: `--headless`, `--max N` (default 3), `--minutes N` (a child's time
limit per attempt), `--dry-run`. If every other argument names an existing
`*.md` file, those are the briefs; else the rest is the goal. Scripts are in
this skill's `scripts/` folder; run them with `python`.

Work from the main checkout (the first entry of `git worktree list`). Never
commit to `main`, edit a brief's product files, or implement anything:
children do. Children never ask the user; they send you results, questions and
blockers. When this session has a coordinator itself, send it what you would
send the user (the `coordinate` skill); approvals stay the user's.

1. **Briefs.** `git fetch origin`. With goal text, use the `spec` skill's
   format to split the goal into briefs that each ship on their own, each
   naming every file it touches. Prefer briefs that touch disjoint files; a
   file several need belongs to one brief, and the others depend on it.
   Ask the user once: one line per brief (title, files, wave) and "Reply go,
   or say what to change". Exclude, with the reason, a brief that is
   missing, outside this repository, a duplicate, or already merged (a
   merged PR from `feat/<slug>`, slug as `ship` defines it).
2. **Waves.** `python scripts/parallel-plan.py <briefs> --max N`. Briefs that
   share a path, or depend on another, go to a later wave. With
   `--dry-run`, print the waves, overlaps and each child's command, then end.
3. **Launch a wave.** Skip a brief whose dependency did not merge. A child's
   prompt is your agent's way to start the `ship` skill on `<brief>` (in
   Claude Code `/agent-kit:ship <brief>`), a blank line, and the child note
   below.
   - **Headless** (the default): make a log folder in the OS temp folder,
     then per brief run in the background, from the main checkout:
     `python scripts/run-child.py --agent <this agent: claude|codex|pi|vibe> --spec "<brief>" --main "<main checkout>" --log "<log dir>" --name "<brief name>"`,
     plus `--timeout <N × 60>` with `--minutes N` (else
     `.agent-kit/parallel.json`'s `timeout_minutes`, else 2 hours). It
     resumes a child once unless it merged or stopped, keeps the machine
     awake and writes `<name>.status.json`. The headless prompt carries the
     `Coordinator:` line itself.
   - **Sessions**: without `--headless`, when your agent can start separate
     sessions that report back to you (the Claude desktop app can), start
     one per brief with the prompt above instead, in a fresh context, in
     your own permission mode or a lower one.
4. **Coordinate.** Stay idle while children work; never poll on a timer. On
   every wake, read the children's reports or status files and send the
   user one message: first a **Needs you** block when a child waits (one
   numbered item each: what it needs, options A/B, your recommendation,
   what is blocked meanwhile; never approve a permission prompt for the
   user), then a table `| Child | Brief | Wave | State | PR | Evidence | Next |`.
   Pass the user's answers to the child, quoting them; for a headless child,
   add the quote to its stop marker and launch it again. A wave ends when each
   child merged or stopped; then launch the next. When a stopped child
   later merges, launch the briefs skipped because of it.
5. **Done children.** Check the PR is merged (`gh pr view <PR> --json
   state`) and the clean-up happened (no worktree, no local or remote
   `feat/<slug>`). Finish it yourself only when nothing is uncommitted and
   the branch tip is the merged PR's head; else send the child back. Never
   delete a stopped child's worktree or branch. Report a finished session
   child as ready to archive; archive it only when the user says so.
6. **Finish.** `git fetch origin`; run the suite in a detached temporary
   worktree of `origin/main` outside the repo, then remove it; fast-forward
   local `main` when it is checked out and clean.
7. **Report.** `Done: <n> of <m> merged`, then one table: brief, wave,
   status (`merged`, `stopped`, `timed out`, `skipped`, `excluded`), PR,
   evidence (a headless child's is in its log), attempts. Then each stop's reason from `.agent-kit/ship-stop/<slug>.md`,
   the overlaps, the suite result on `main`, and the leftovers. Rerunning
   the same `parallel` continues the batch: merged briefs are skipped and
   each `ship` resumes its branch.

Child note (replace `<coordinator>` with how the child reaches you: your
session id, or "headless runner"):

```
Coordinator: <coordinator>
You are a child of that session; never ask the user. Ship the brief above
to its squash-merge on main. End each turn with a report that starts:
  Status: <done | stopped | needs-user> - <one-line summary>
  Branch: feat/<slug>
  PR: <url or none>
  Evidence: <link or file path>
For needs-user only, add Question, Options (A, B), Recommend and Blocked
meanwhile lines, and send it only for a decision only the user can make
(scope, business, irreversible) with no reversible answer to go on with.
Done means ship's Report line: merged, verified, worktree and branches
removed. Leave local main alone. If the coordinator sends an answer or a
fix, apply it and run ship again: it continues your branch.
```
