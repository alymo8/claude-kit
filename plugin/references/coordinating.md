# Coordinator playbook

The session that starts other sessions with the desktop app's
`start_session` is their **coordinator** (workspace rules, "Coordinating
sessions"). Each child ships one spec with `/ship`, to its own
squash-merge on `main`. This playbook is how the coordinator briefs the
children, hears them on time, keeps the user informed, and checks that
each child cleaned up.
<!-- full-only -->
`/parallel` follows it. Headless `ship-child.py` children cannot talk, so
for them only the Status table and Done, archive and verify apply.
<!-- /full-only -->
<!-- full-only -->
`<plugin root>` is the plugin root stated in the kit map, else
`~/.claude/skills/agent-kit`.
<!-- /full-only -->

## How you hear from children

- The app tells you about a child only when the child ends a turn and you
  are idle; it then wakes you with a side-sessions event that quotes the
  child's last message. A `/ship` child ends its turn only when it has
  merged, stopped, or needs the user, so each wake is news.
- Two cases go unheard: you are busy with your own long work (the note
  waits), or a child is stuck on a permission prompt, which never ends its
  turn (its `list_sessions` state is `needs_input`).
- The app forbids polling. Hearing on time is behaviour on both sides:
  children end their turn when they need you (Child brief footer), and you
  stay idle and check on every wake (Staying reachable).

## Child brief footer

A child's prompt is `/ship <spec>` (the plugin's namespaced form, such as
`/agent-kit:ship <spec>`), a blank line, and the footer below with
`<coordinator id>` replaced by your `local_…` id from `get_session` on
yourself. Work without a spec gets one first: write a short spec with a
`## Scope` list of the paths it touches. Start each child with
`permission_mode: "auto"` when your own mode is `auto` or
`bypassPermissions` (a child may start only in your mode or a lower one),
else leave the mode out. Never raise a child's mode with
`set_session_permission_mode`: that puts an approval card in front of the
user.

```
Coordinator: <coordinator id>
You are a child of that session; never ask the user. Ship the spec above
with /ship to its squash-merge on main; /ship asks nothing and takes the
simplest reversible answer to an open question, listing it in the PR body.

Your last message in each turn is your report; the app delivers it to the
coordinator. Start it with one line:
  Status: <state> - <one-line summary>
where state is one of done, stopped, needs-user, followed by
  Branch: feat/<slug>
  PR: <url or none>
and, for needs-user only:
  Question: <the question>
  Options: A) <option> B) <option>
  Recommend: <letter>, because <reason>
  Blocked meanwhile: <what stops until it is answered>
Send needs-user only when /ship's stop rules leave a decision that only
the user can make (business, scope, irreversible) and no reversible answer
lets work continue; then end the turn at once.

Done means /ship's Report line: the PR merged, origin/main verified, the
worktree removed, feat/<slug> deleted locally and on origin, scratch files
and any Docker resources you started removed (Docker hygiene in
engineering-practices.md). Leave local main as it is: the coordinator
fast-forwards it once at the end. Stopped means /ship's Stopped line, with
.claude/ship-stop/<slug>.md written.

If the coordinator sends you an answer or a fix, apply it and run /ship
<spec> again: it continues your branch.
```

Turn Remote Control off for each child right after starting it, where the
agent can (`set_remote_control`).

## Status table

Every message you write to the user while children exist starts with the
Needs you block when any child waits (Needs-you briefs), then a table of
your children, built from `list_sessions {"linked": true}` (app) or the
runners' status files (headless) and the children's latest reports:

```
| Session | Spec | Wave | State | PR | Next |
|---|---|---|---|---|---|
```

- **Session** is a link `[title](#local_<id>)`; `local_<id>` is the
  session's `sessionId` as `list_sessions` gives it (it already starts with
  `local_`). A headless child shows its log file name instead.
- **State** is the child's last reported state (`working` until its first
  report), overridden by the app's `needs_input` (shown as "waiting: prompt
  in its window") or `failed`.
- After the table, one line per child whose state changed since your last
  message; no other narration.
- An archived child drops out of the table after the message that reports
  it archived and clean.

## Needs-you briefs

When any child reported `needs-user` or shows `needs_input`, a **Needs
you** block comes first, above the table, with one numbered item per
waiting child, the one blocking the most work first. The words "Needs you"
appear only as this block's heading.

```
**Needs you**
1. [Session title](#local_<id>): <what it needs, one sentence>.
   A) <option> B) <option>. I recommend A because <reason>.
   Blocked meanwhile: <what stops until you answer>.
   Reply: "1A" or your own answer.
```

- A child on a permission prompt gets an item too: what the prompt is for
  if the child reported it (else "a permission prompt"), the options A)
  approve it in its window B) deny it there, your recommendation, and the
  line "Open its window to answer; I cannot approve prompts for you."
- Never approve a prompt on the user's behalf.
- When the user replies, send the answer to the child (`SendMessage` with
  `to` its `local_…` id), quoting the user's words, and record it in the
  next table's Next column.

## Staying reachable

- Keep yourself idle: your own work beyond a few tool calls goes to
  subagents or background commands, so a child's note wakes you promptly.
- On every wake (a user message, a side-sessions event or a finished
  background runner), first run `list_sessions {"linked": true}` and brief
  any child newly in `needs_input` or `failed`, even if no note came. This
  is how a child stuck on a prompt is caught: at your next wake, not by
  polling.
- You never schedule wake-ups or loops to watch children.

## Done, archive and verify

On a child's `done` report, in order:

1. Check its PR is merged:
   `gh pr view <PR> --json state,mergeCommit,headRefOid` shows `MERGED`. If
   not, send the child the finding and archive nothing.
2. Check the clean-up: `git worktree list` does not show its worktree, the
   folder is gone from disk, `git branch --list feat/<slug>` prints nothing
   and `git ls-remote --heads origin feat/<slug>` prints nothing. Remove
   what is left yourself only when `git status` there prints nothing and
   the branch tip is the PR's `headRefOid` (nothing was committed after
   the merge); else send the child back to finish.
3. Archive the child with `archive_session`. If the app refuses (the child
   is still working, pinned, holds unsaved changes or is open on screen),
   keep its row with the reason in Next, and put it in the Needs you block
   when only the user can clear the reason (for example, closing its
   window).
4. Report the child in the next table as "merged, archived, clean".

On a `stopped` report, keep the child (do not archive it), read its stop
marker, and either send it a fix it can apply (an engineering answer you
can give, then it reruns `/ship`) or put the decision in the Needs you
block. Never delete a stopped child's worktree or branch.

Never archive, remove or delete anything with uncommitted changes or
commits not on `origin/main`; ask the user in the Needs you block instead.
Archiving is reversible, and the workspace rule is the user's standing yes
for it.

## Grandchildren

A child whose spec turns out to need splitting starts its own children the
same way and becomes their coordinator: it applies this playbook to them,
reports `done` only after they have all merged and been verified, and puts
their Needs-you items into its own `needs-user` report.
