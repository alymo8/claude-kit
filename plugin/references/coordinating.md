# Coordinator playbook

The session that starts other sessions with the desktop app's
`start_session` is their **coordinator** (workspace rules, "Coordinating
sessions"). This playbook is how it keeps the user informed, hears its
children on time, cleans up after them and merges their work into one
integration branch whose pull request the user merges. It covers separate
app sessions only.<!-- full-only --> `/parallel` lanes and `/ship-many` children keep their own flows.<!-- /full-only -->
<!-- full-only -->
`<plugin root>` is the plugin root stated in the kit map, else
`~/.claude/skills/agent-kit`.
<!-- /full-only -->

## How you hear from children

- The app tells you about a child only when the child ends a turn and you
  are idle; it then wakes you with a side-sessions event.
- Two cases go unheard: you are busy with your own long work (the note
  waits), or a child is stuck on a permission prompt, which never ends its
  turn, so no note is sent (its `list_sessions` state is `needs_input`).
- The app forbids polling. Hearing on time is behaviour on both sides:
  children end their turn when they need you (Child brief footer), and you
  stay idle and check on every wake (Staying reachable).

## Child brief footer

A child's prompt is a task, or a spec to implement, plus the footer below.
Never start a child with `/ship` or `/ship-fast`<!-- full-only --> or `/ship-many`<!-- /full-only -->: they run to
their own pull request or merge on `main`, which the integration branch
replaces. A batch whose parts should each ship to `main` on their own is not
an integration batch<!-- full-only -->; the user runs `/ship-many` for it<!-- /full-only -->.

Before the first child, run `get_session {"session_id": "self"}` for your
own `local_…` id and permission mode. Start each child with
`start_session` and `permission_mode: "auto"` when your own mode is `auto`
or `bypassPermissions` (a child may start only in your mode or a lower
one); otherwise leave `permission_mode` out, so the child inherits your
mode. Never raise a child's mode with `set_session_permission_mode`: that
puts an approval card in front of the user. Append this footer to every
child's prompt, with `<coordinator id>` replaced by your id:

```
Coordinator: report to session <coordinator id>, never to the user.
Send each report with SendMessage, `to` set to that id; if SendMessage is
not available, use the app's send_message with session_id "parent".
Every report starts with one line:
  Status: <state> - <one-line summary>
where state is one of working, needs-user, blocked, done, followed by
  Branch: <your branch>
and, for needs-user only:
  Question: <the question>
  Options: A) <option> B) <option>
  Recommend: <letter>, because <reason>
  Blocked meanwhile: <what stops until it is answered>

Questions: carry on with the recommended reversible answer and report it
in your next report. When the question is the user's to answer (business,
scope, irreversible) and no reversible answer lets work continue, send a
needs-user report and end the turn at once, so the app wakes the
coordinator.

Done means: everything committed and pushed to your branch, the repo's
tests pass, scratch files you made outside the repo deleted, any Docker
resources you started removed (Docker hygiene in
engineering-practices.md), and no PR opened: the coordinator's integration
PR is the only PR. Then send a done report and end the turn.

Grandchildren: if you start sessions, you are their coordinator. Apply the
Child brief footer, Status table, Needs-you briefs, Staying reachable and
Done, archive and verify sections of the coordinator playbook to them, and
archive and verify each before you report done yourself. Merge their
branches into your own branch (git merge --no-ff, then the repo's checks).
You never create an integration/ branch and never run Release. Their
Needs-you items go into your own needs-user report, your status table into
your reports, and where Done, archive and verify says "integration branch"
it means your own branch.
```

## Status table

Every message you write to the user while children exist starts with the
Needs you block when any child waits (Needs-you briefs), then a table of
your linked sessions, built from `list_sessions {"linked": true}` and the
children's latest reports:

```
| Session | Task | State | Branch | Next |
|---|---|---|---|---|
```

- **Session** is a link `[title](#local_<id>)`; `local_<id>` is the
  session's `sessionId` as `list_sessions` gives it (it already starts with
  `local_`).
- **State** is the child's last reported state, overridden by the app's
  `needs_input` (shown as "waiting: prompt in its window") or `failed`.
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
- When the user replies, forward the answer to the child, quoting the
  user's words, and record it in the next table's Next column.

## Staying reachable

- Keep yourself idle: your own work beyond a few tool calls goes to
  subagents or background commands, so a child's note wakes you promptly.
- On every wake (a user message or a side-sessions event), first run
  `list_sessions {"linked": true}` and brief any child newly in
  `needs_input` or `failed`, even if no note came. This is how a child
  stuck on a prompt is caught: at your next wake, not by polling.
- You never schedule wake-ups or loops to watch children.

## Done, archive and verify

On a child's `done` report, in order:

1. Check the child's worktree has no uncommitted changes
   (`git -C <child worktree> status --porcelain` prints nothing) and its
   branch is pushed (`git fetch origin <branch>` succeeds and
   `git rev-list origin/<branch>..<branch>` prints nothing). If not, send
   the child back to finish, and archive nothing.
2. Merge the child's branch into the integration branch (Integration
   branch). On a failing check or a conflict, archive nothing and send the
   child the failure to fix. A conflict that is only mechanical (both sides
   kept, no behaviour to choose) you resolve yourself:
   in the integration worktree run
   `git merge --no-ff -m "integrate: <branch>" <branch>`, fix the files,
   `git add` them, `git commit --no-edit`, run the checks, and push only if
   they pass (else `git reset --hard HEAD~1` and send the child the
   failure); once pushed, go on to step 3.
3. Archive the child with `archive_session`. If the app refuses (the
   child is still working, pinned, holds unsaved changes or is open on
   screen), stop here for that child: keep its row with the reason in
   Next, and put it in the Needs you block when only the user can clear
   the reason (for example, closing its window).
4. Remove the child's worktree if the app kept it (the app's worktree
   clean-up, else `git worktree remove <path>` when `git status` there is
   clean). Confirm `git merge-base --is-ancestor <branch> integration/<batch>`
   succeeds (that check is what makes `-D` safe: the branch is merged into
   the integration branch, not into `main`), then delete the branch locally
   (`git branch -D <branch>`) and on the remote
   (`git push origin --delete <branch>`).
5. Verify the clean-up.
   <!-- full-only -->
   `python <plugin root>/scripts/integrate.py verify-clean --branch <branch> --worktree <path>`
   must exit 0.
   <!-- /full-only -->
   <!-- lite-only (agent-kit-lite only; agent-kit ignores this block)
   All of these must hold: `git worktree list` does not show `<path>`, the
   folder is gone from disk, `git branch --list <branch>` prints nothing and
   `git ls-remote --heads origin <branch>` prints nothing.
   -->
6. Report the child in the next table as "archived, clean", with the
   verify result.

Never archive, remove or delete anything with uncommitted changes or
commits not in the integration branch; ask the user in the Needs you block
instead. Archiving is reversible, and the workspace rule is the user's
standing yes for it and for the merges into the integration branch,
replacing a per-session ask.

## Integration branch

- At the first child's `done` report, create the integration branch
  `integration/<batch>` from `origin/main` in
  `.worktrees/integration-<batch>` and push it with upstream (`<batch>` is
  a short name for the batch: letters, digits, `.`, `_`, `-`).
  <!-- full-only -->
  `python <plugin root>/scripts/integrate.py start --name <batch>` does
  this (exit 2: the branch exists already).
  <!-- /full-only -->
  <!-- lite-only (agent-kit-lite only; agent-kit ignores this block)
  In git: `git fetch origin`,
  `git worktree add --no-track -b integration/<batch> .worktrees/integration-<batch> origin/main`,
  then `git -C .worktrees/integration-<batch> push -u origin integration/<batch>`.
  -->
- Merge each done child with `--no-ff`, run the repo's checks (its test and
  lint lines from `CLAUDE.md` or `AGENTS.md`) in the integration worktree,
  and push only after they pass; on a failure put the branch back as it
  was.
  <!-- full-only -->
  `python <plugin root>/scripts/integrate.py merge --name <batch> --branch <branch> --check "<cmd>"`
  does this, one `--check` per command: exit 3 is a conflict (merge
  aborted, files listed), exit 4 a failing check (branch reset, last 40
  output lines shown). `integrate.py status --name <batch>` lists the
  merged branches.
  <!-- /full-only -->
  <!-- lite-only (agent-kit-lite only; agent-kit ignores this block)
  In git, in the integration worktree:
  `git merge --no-ff -m "integrate: <branch>" <branch>` (or
  `origin/<branch>` when it is not local); on a conflict
  `git merge --abort`; run each check, and on a failure
  `git reset --hard HEAD~1`; else `git push`.
  -->
- Children stay independent: they do not merge the integration branch into
  theirs unless you send one back to fix a conflict.

## Release

When every child is merged, archived and verified:

1. Bring the integration branch up to date: note its tip, then
   `git fetch origin` then `git merge origin/main` in its worktree (never
   rebase), run the checks,
   push. A conflict that is only mechanical you resolve yourself: fix the
   files, `git add` them, `git commit --no-edit` (keep git's default merge
   message, never an `integrate:` one), run the checks, and push only if
   they pass; any other conflict: `git merge --abort` and ask the user in a
   Needs you item. A failing check: fix it on the integration
   branch (a subagent's commit), rerun the checks, and push only when they
   pass; if it cannot be fixed, `git reset --hard <noted tip>` and ask the
   user in a Needs you item.
2. Open one pull request from `integration/<batch>` to `main`, bind it to
   the session and turn on Auto-fix (workspace rules).
3. Review it: run `agent-kit:review` once per spec the batch implemented,
   or the `code-review` skill when it has none, and fix what it finds.
4. Run `agent-kit:capture-learnings` on the integration branch.
5. **Stop** with one message: the pull request link, CI state, what is in
   it (one line per child) and "ready for you to merge and deploy".

After the user merges it, remove the integration worktree and delete the
branch (`superpowers:finishing-a-development-branch`).
