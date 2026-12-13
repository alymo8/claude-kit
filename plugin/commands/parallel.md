---
description: Use to ship one goal or several specs at once - this session coordinates, each spec runs as its own child /ship (an app session, or headless) to its own squash-merge on main, in waves of specs that share no files
argument-hint: "<goal text | spec.md [spec.md ...]> [--headless] [--max N] [--minutes N] [--dry-run]"
disable-model-invocation: true
---

Coordinate a batch: each spec ships through its own child `/ship`, and this
session, the coordinator, plans the waves, starts the children, hears them,
and reports. Invoking `/parallel` is the user's approval for every child's
`/ship`, merges included. With goal text, the only stop for the user is the
approval of the split (step 2).

Where `${CLAUDE_PLUGIN_ROOT}` is not expanded, use the plugin root stated in the kit map, else `~/.claude/skills/agent-kit`, in its place.
Scripts run as `python "${CLAUDE_PLUGIN_ROOT}/scripts/<name>.py"`.

Parse `$ARGUMENTS`: the flags `--headless`, `--max N` (default 3, at least
1), `--minutes N` (a headless child's time limit per attempt) and
`--dry-run`; then, if every other token names an existing `*.md`
file, those are the specs; else the remaining text is the goal.

The coordinator works in the **main checkout** (the first entry of
`git worktree list`). If this session is in a worktree, leave it first
(`ExitWorktree` with `keep`). It never commits to `main`, never edits a
spec's product files and never implements anything: children do.

## Stops

Report the reason in one line and end, launching nothing new:
`git fetch origin` fails; `--max` is below 1; every spec is excluded;
`parallel-plan.py specs` exits non-zero (show its stderr); a headless run
and `claude --version` older than 2.1.259 (needed for
`--permission-prompts`); with goal text,
the user does not approve the split. A child that stops never stops the
batch: only its dependents are skipped.

## Steps

1. **Pre-flight.** `git fetch origin`. Record the start time (UTC). Resolve
   each spec to a path relative to the main checkout, `/` separators, and
   exclude, with the reason: `not found`; `outside the main checkout` (not
   under its root, or under another worktree's); `not in this repository`
   (`git -C <spec's folder> rev-parse --show-toplevel` differs);
   `duplicate` (same resolved path); `duplicate slug` (same slug as an
   earlier spec, slug as `/ship` defines it). A spec with a merged PR from
   `feat/<slug>` titled with its first `# ` heading
   (`gh pr list --head feat/<slug> --state merged --json title`) is
   `already merged`: rerunning the same `/parallel` continues a batch.
2. **Specs from a goal.** With goal text only. Use
   `superpowers:brainstorming` to split the goal into specs that each ship
   on their own, asking the user only the decisions the design needs. Each
   spec has a `## Scope` whose **In:** list names, in backticks, every path
   it creates or changes, and, when it builds on another spec of the batch,
   a header line `- **Depends on:** <that spec's file name>`. Prefer specs
   that touch disjoint files; a file several need (an index, a registry)
   belongs to one spec, and the others depend on it. Write them as
   `docs/superpowers/specs/<today>-<slug>-design.md`, ordered so a spec
   comes after those it depends on. Then ask once, in one message: one line
   per spec (title, files, wave from step 3) and "Reply go, or say what to
   change". Change and ask again until the user says go.
3. **Waves.** Run `parallel-plan.py specs <specs> --max N` from the main
   checkout. Specs that share a path, or that depend on another, go to a
   later wave. With `--dry-run`, print the exclusions, waves, overlaps and
   each child's prompt or command, then end.
4. **Launch a wave.** A spec whose header has `- **Ship:** full` runs
   `/agent-kit:ship --full <spec>`; any other runs `/agent-kit:ship <spec>`.
   Skip a spec whose dependency (an earlier spec it overlaps or names in
   `Depends on`) did not merge, as `skipped: <dependency> <its status>`.
   - **App sessions** (the default; `--headless` or no `start_session` tool
     means headless). First `get_session` on yourself for your id and
     permission mode. Per spec, `start_session` with: the prompt (the
     `/agent-kit:ship` line, a blank line, then the Child brief footer of
     `${CLAUDE_PLUGIN_ROOT}/references/coordinating.md`), a title
     `ship: <slug>`, `initiation: "user_asked"`, `context: "fresh"`,
     `use_worktree: false` (`/ship` makes its own worktree), and
     `permission_mode: "auto"` when your mode is `auto` or
     `bypassPermissions`, else no mode. Then turn Remote Control off for
     the child where the agent can (`set_remote_control`). If
     `start_session` refuses (for example, the user is on Remote Control
     and the repo is another folder), run this wave and the rest of the
     batch headless and say why in one line.
   - **Headless.** Create `<tmp>/claude-parallel/<repo>-<YYYYMMDD-HHMMSS>/`
     (`<tmp>` the OS temp folder, `<repo>` the main checkout's folder name,
     the start time). Per spec, one background Bash command from the main
     checkout:
     `python "${CLAUDE_PLUGIN_ROOT}/scripts/ship-child.py" --spec "<spec>" --main "<main checkout>" --log "<log dir>" --name "<spec file name without .md>"`,
     plus `--timeout <N × 60>` with `--minutes N`. Each attempt gets that
     limit, else the repo's `timeout_minutes` in `.claude/ship-child.json`,
     else 2 hours; the child is told it. The runner resumes once unless the
     child merged or stopped (a killed attempt resumes), keeps the machine
     awake, and writes `<name>.status.json`. For a repo whose CI alone
     takes most of an hour, suggest a `.claude/ship-child.json` in the
     report.
5. **Coordinate.** Follow `coordinating.md`: stay idle while children
   work, and on every wake list the linked sessions (app) or read the
   finished runners' status files (headless), then send the user the
   status table with Needs-you briefs first. A wave ends when each of its
   children is `done` (its PR merged) or not (stopped, timed out, failed);
   then launch the next wave. Children of one wave never wait on each
   other. When a stopped child later merges (after a fix you sent it),
   launch the specs skipped because of it as a new wave.
6. **Finish.** After the last wave: `git fetch origin`; run the suite from
   `CLAUDE.md` in a detached temporary worktree of `origin/main` outside the
   repo, then remove it; fast-forward local `main` to `origin/main` when it
   is checked out. Untracked spec copies that block the fast-forward are
   removed first, each only when identical to its file on `origin/main`. For each merged child, run
   `coordinating.md` "Done, archive and verify". List as leftovers every
   `feat/` worktree and branch of a stopped child, with its
   `.claude/ship-stop/<slug>.md`, and never delete them.
7. **Report.** Start with `Done: <n> of <m> merged`, then one table: spec,
   wave, status (`merged`, `stopped`, `timed out`, `skipped`, `excluded`,
   `already merged`), PR, merge commit, attempts and cost (headless, from
   the status files), session (app, as a link). Then each stop's reason
   from its marker, the overlaps from step 3, the suite result on `main`,
   and the leftovers. To continue a stopped batch, rerun the same
   `/parallel` after fixing the cause: merged specs are skipped and each
   `/ship` resumes its branch.
