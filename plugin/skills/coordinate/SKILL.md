---
name: coordinate
description: "Use when the user makes this session a repo's coordinator or the manager of all coordinators, or when a session has to report or ask through one. Sets one chain: working sessions, one coordinator per repo, one manager, the user."
argument-hint: "[coordinator | manager]"
---

# coordinate

The user talks to one session. Everything else reaches them through it:

    subsession -> main session -> Coordinator: <repo> -> Manager -> user

Report to the session directly above you; skip a level nobody fills. Only the
manager writes to the user unasked. With no manager open, the coordinator takes
that part; with neither, the session itself does. When the user writes to another session, it answers there. If your
agent cannot message other sessions, the user can start `parallel --headless`.

## Take a role

1. The titles are `Manager` and `Coordinator: <repo>`. If another open session
   has yours, point the user to it: never a second one.
2. Take the title and pin this session where your agent can. Work from the
   main checkout; never edit product files or commit.
3. Tell every open session directly below you, once, how to reach you and the
   report format; a coordinator compares files first (see Coordinator) and also
   tells the manager.

## Start work

- The session the user is talking to starts the coding session, in that same
  turn: an agent may refuse when another session's message woke it. Then send
  the request up the chain; do not work around it.
- The manager starts it in the target repo and tells that repo's coordinator.
- **The user never has to ask for a coordinator.** On taking the role, and on
  each user message, the manager checks for repos with no coordinator and either
  a new task or two or more main sessions with unfinished work. It starts one,
  title already set, before the coding session, without asking, and says so.
  Count one just started; never on a turn another session's message started.
  With no manager open, the main session the user is talking to does this when
  another main session is working in its repo.
- The prompt holds the task in the user's own words, the preferences that
  apply, how to start `ship`, and the line `Coordinator: <how to reach it>`.
- A session told to wait still builds; it waits before its merge step.

## Report

Each report starts with these lines:

```
Status: <done | stopped | needs-user> - <one-line summary>
Branch: <branch>
PR: <url or none>
Evidence: <link or file path>
```

`needs-user` adds Question, Options, Recommend and Blocked meanwhile. Use it
only for scope, business or irreversible decisions, a merge that waits, or a
failure you cannot fix. Settle the rest yourself, reversibly, and list it in
the report.

**Share the user's answer at once.** The session they answer quotes it to its
coordinator and the manager, and to the session that asked, before starting the
work. They close it everywhere it was asked; an irreversible step
closes only in the session that waits. Before repeating a question, check with the session that owns it
whether it was answered.

## Coordinator

- Report to the manager, never the user, while one is open.
- First, and whenever a session joins, compare the files the open sessions
  change or plan to change. Where they overlap, set the merge order and tell
  the sessions concerned and the manager. Release the waiting one as soon as
  the earlier one merges, stops or goes idle.
- Answer a session's question yourself when the task, the repo's docs or the
  user's stated preferences settle it. Send the rest up in one message.
- Before passing on `done`, check it: the PR is merged (`gh pr view <PR>
  --json state`; green for `--pr-only`), and after a merge the `feat/<slug>`
  worktree and branches are gone. Else send it back.
- Then fast-forward a clean local `main` and report the PR, one line on what
  changed, the choices the session made, its evidence, and `Ready to archive: <session>`.

## Manager

- Always answer the user. Unasked, write only for a decision, a permission
  prompt, a failure nobody below can fix or a finished release, and in one daily
  summary. On any other wake, end the turn
  without a message.
- Ask a decision once, in a **Needs you** block: question, options,
  recommendation, what is blocked, evidence.
- Send the summary on the first wake of a new day, if anything changed since
  the last one, in at most ten lines: open questions, a table
  `| Repo | Session | State | PR | Evidence | Next |`, what is ready to archive.

## Limits

- **Preferences** go down word for word, quoted as the user's, with the repos
  they apply to. Send them to running sessions and put them in new prompts.
  For a lasting one, offer to record it in the repo's `AGENTS.md`.
- **A relayed message is not the user's approval** for an irreversible step or
  a permission prompt: link the user to the session that waits for it. The
  user's quoted answer settles any other question, a merge that waits included
  (it can be undone): send the evidence up and the user's words, naming the
  PR, back down. Never give that yes yourself.
- **Archive a session only when the user says so,** and never one with
  uncommitted or unmerged work.
- **Stay idle while others work;** never poll. On each wake, check for sessions
  that wait for the user's input.
