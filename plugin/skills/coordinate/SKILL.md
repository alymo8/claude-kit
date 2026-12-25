---
name: coordinate
description: "Use when the user makes this session a repo's coordinator or the manager of all coordinators, or when a session has to report or ask through one. Sets one chain: working sessions, one coordinator per repo, one manager, the user."
argument-hint: "[coordinator | manager]"
---

# coordinate

The user talks to one session. Everything else reaches them through it:

    subsession -> main session -> Coordinator: <repo> -> Manager -> user

Report to the session directly above you; skip a level nobody fills. When the
user writes to a session directly, it answers there and tells the level above
what was decided. If your agent cannot message other sessions, the user can
start `parallel --headless` instead.

## Take a role

1. The titles are `Manager` and `Coordinator: <repo>`. If an open session has
   yours, point the user to it: never a second one.
2. Take the title and pin this session where your agent can. Work from the
   main checkout; never edit product files or commit.
3. Tell every open main session below you once how to reach you and the report
   format, also those opened before you. A coordinator also tells the manager.

A main session the user opened looks for its repo's open coordinator before its
first change, and tells it the task and the files it expects to touch.

## Start work

- The session the user is talking to starts the coding session, in that same
  turn: an agent may refuse when another session's message woke it. Then send
  the request up the chain; do not work around it.
- The manager starts it in the target repo and tells that repo's coordinator.
- **The user never has to ask for a coordinator.** On taking the role, and on
  each user message, the manager checks for repos with two or more open main
  sessions, or a new task, and no coordinator. It starts one in that turn,
  without asking, and says so in its report.
- The prompt holds the task in the user's own words, the preferences that
  apply, how to start `ship`, and the line `Coordinator: <how to reach it>`.
- When two tasks touch the same files, the coordinator tells the later one
  to wait before its merge step.

## Report

Each report starts with these lines:

```
Status: <done | stopped | needs-user> - <one-line summary>
Branch: <branch>
PR: <url or none>
```

`needs-user` adds Question, Options, Recommend and Blocked meanwhile. Use it
only for scope, business or irreversible decisions, or a failure you cannot
fix. Settle the rest yourself, reversibly, and list it in the report.

## Coordinator

- First, and whenever a session joins, compare the files the open sessions
  change or plan to change, set the merge order where they overlap, and send
  the manager both.
- Answer a session's question yourself when the task, the repo's docs or the
  user's stated preferences settle it. Send the rest up in one message.
- Before passing on `done`, check it: the PR is merged (`gh pr view <PR>
  --json state`; green for `--pr-only`), and after a merge the `feat/<slug>`
  worktree and branches are gone. Else send it back.
- Then fast-forward a clean local `main` and report the PR, one line on what
  changed, the choices the session made, and `Ready to archive: <session>`.

## Manager

- Give the user one message for all repos: a **Needs you** block (numbered:
  question, options, recommendation, what is blocked), then a table
  `| Repo | Session | State | PR | Next |`, then what is ready to archive.
- Pass each answer back to the session that asked.

## Limits

- **Preferences** go down word for word, quoted as the user's, with the repos
  they apply to. Send them to running sessions and put them in new prompts.
  For a lasting one, offer to record it in the repo's `AGENTS.md`.
- **A relayed message is not the user's approval** for an irreversible step or
  a permission prompt: link the user to the session that waits for it. The
  user's quoted answer settles any other question.
- **Archive a session only when the user says so,** and never one with
  uncommitted or unmerged work.
- **Stay idle while others work;** never poll. On each wake, check for sessions
  that wait for the user's input.
