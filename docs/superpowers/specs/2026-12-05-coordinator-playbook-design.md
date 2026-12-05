# Coordinator playbook: timely briefs, self-cleaning sessions and one integration branch

- **Status:** approved
- **Date:** 2026-12-05
- **Frozen:** `plugin/evals/coordinator-brief/**`, `tests/test_integrate.py`, `tests/test_coordinating_playbook.py`, `tests/test_workspace_rules_inject.py`

## Purpose

When a session starts others (with the desktop app's `start_session`), the
workspace rules ([ADR 0066](../../../knowledge/decisions/0066-coordinating-sessions.md))
make it the **coordinator**: it is the only session that talks to the user,
and children report to it. The rule is two bullets. It says nothing about
how the coordinator keeps the user informed, when, or what happens to a
child once its work is done. Two live batches on 2026-12-05 show the gaps:

- a coordinator in a project repo has seven children sitting idle with open
  PRs, none archived, and is merging their branches into an integration
  branch by hand;
- another coordinator had an archive attempt rejected by a hook, and there
  is no written procedure for archiving a child app session (the kit's
  `/archive-session` covers Vibe only) or for checking clean-up.

The user wants four things, in their words: to know what the sub-sessions
are doing from the coordinator session; a clear brief, right after a
session starts waiting on them, saying which session it is and what it
needs; autonomy, meaning sessions get archived when done and clean-ups are
done and verified, by sub-sessions too; and autonomous merging of the
children's work into one branch, from which the merge to `main` and the
deployment start.

This spec adds a **coordinator playbook** (a reference file the rule points
to) and an **integration script**, so any coordinator in any repo using the
kit does all four the same way.

## Scope

**In:**

- `plugin/references/coordinating.md` (new): the playbook. Sections: Child
  brief footer, Status table, Needs-you briefs, Staying reachable, Done,
  archive and verify, Integration branch, Release.
- `plugin/scripts/integrate.py` (new): `start`, `merge`, `status` and
  `verify-clean` subcommands (see "The integration script").
- `plugin/rules.md` "Coordinating sessions": one more bullet pointing to the
  playbook and naming its four duties; the section stays outside every
  full-only mark.
- ADR 0068, or the next free number at merge time (amends ADR 0066), and
  its index row.
- `scripts/build-lite.py`: scan the transformed `plugin/rules.md` text for
  `references/*.md` names before resolving the reference queue, so a
  reference named only in the rules ships in `lite/` (today only
  conventions, skills and commands are scanned).
- `tests/test_integrate.py` (new), playbook structure and ADR checks in a
  new `tests/test_coordinating_playbook.py` (new), the rules inject size check
  (existing), and one behaviour eval,
  `plugin/evals/coordinator-brief/` (new).
- `lite/` rebuilt; plugin minor version bump (the next free minor at merge
  time, like the ADR number).

**Out:**

- `/parallel` (Agent Teams lanes): it keeps its own goal-branch flow (ADR
  0065). The playbook covers separate sessions only.
- `/ship-many`: its headless children squash-merge their own PRs and are not
  app sessions; unchanged.
- Notifications outside the app (phone, messaging). Updates appear in the
  coordinator's own conversation; Remote Control already mirrors it.
- Merging the integration PR to `main` and deploying: the user does that.
- Tidying today's live batches; once this ships, the user can ask each
  coordinator to apply the playbook.

## Design

### How a coordinator hears about its children (constraint)

The desktop app tells a coordinator about a child only when the child ends
a turn **and** the coordinator is idle; it then wakes the coordinator with a
side-sessions event. Two cases go unheard:

1. the coordinator is busy with its own long work, so the note waits;
2. a child is stuck on a permission prompt, which never ends its turn, so no
   note is sent; its sidebar state is `needs_input`.

The app forbids polling. The playbook therefore makes hearing on time a
matter of behaviour on both sides (see "Staying reachable"), not of a timer.

### Child brief footer

The coordinator appends one fixed block, the **footer**, to every child's
`start_session` prompt. The playbook holds its text. It tells the child:

- **Report to the coordinator**, by `SendMessage` to the coordinator's
  `local_…` id (the footer carries it), never to the user. Every report
  starts with one line `Status: <state> - <one-line summary>`, where state
  is one of `working`, `needs-user`, `blocked`, `done`, followed by
  `Branch:` and, for `needs-user`, `Question:`, `Options:` (lettered),
  `Recommend:` and `Blocked meanwhile:` lines.
- **Questions:** carry on with the recommended reversible answer and report
  it in the next report (unchanged from ADR 0066). When the question is the
  user's to answer (business, scope, irreversible) and no reversible answer
  lets work continue, send a `needs-user` report and **end the turn at
  once**, so the app wakes the coordinator.
- **Done means:** everything committed and pushed to the child's branch,
  the repo's tests pass, scratch files the child made outside the repo
  deleted, any Docker resources it started removed (Docker hygiene in
  `engineering-practices.md`), and **no PR opened**: the coordinator's
  integration PR is the only PR. Then send a `done` report and end the
  turn.
- **Grandchildren:** a child that starts sessions is their coordinator and
  applies the footer, Status table, Needs-you briefs, Staying reachable and
  Done, archive and verify sections to them, archiving and verifying each
  before it reports `done` itself. It merges its grandchildren's branches
  into its own child branch (`git merge --no-ff`, then its checks), never
  creates an `integration/` branch and never runs Release. Its grandchildren's
  Needs-you items go into its own `needs-user` report to its coordinator,
  its status table into its reports, and where Done, archive and verify
  says "integration branch" it means the child's own branch.

A child's prompt is a task, or a spec to implement, plus the footer. The
coordinator never starts a child with `/ship`, `/ship-fast` or
`/ship-many`: those run to their own PR or merge on `main`, which the
integration branch replaces. A batch where each part should ship to `main`
on its own is not an integration batch; the user runs `/ship-many` for it.

The coordinator starts children in `auto` permission mode where the app
allows it, so fewer children stall on a permission prompt.

### Status table

Every message the coordinator writes to the user while children exist
starts with the Needs you block when any child waits (see Needs-you
briefs), then a table of its linked sessions, built from
`list_sessions {"linked": true}` and the children's latest reports:

| Session | Task | State | Branch | Next |
|---|---|---|---|---|

- **Session** is a link `[title](#local_<id>)`.
- **State** is the child's last reported state, overridden by the app's
  `needs_input` (shown as "waiting: prompt in its window") or `failed`.
- After the table, one line per child whose state changed since the last
  message; no other narration.
- Archived children drop out of the table after the message that reports
  them archived and clean.

### Needs-you briefs

When any child is `needs-user` or shows `needs_input`, a **Needs you** block
comes first, above the table, one numbered item per waiting child, the one
blocking most work first:

```
**Needs you**
1. [Session title](#local_<id>): <what it needs, one sentence>.
   A) <option> B) <option>. I recommend A because <reason>.
   Blocked meanwhile: <what stops until you answer>.
   Reply: "1A" or your own answer.
```

A child on a permission prompt gets: what the prompt is for if the child
reported it, and "open its window to answer; I cannot approve prompts for
you". The coordinator never approves a prompt on the user's behalf. When the
user replies, the coordinator forwards the answer to the child, quoting the
user's words, and records it in the next table's Next column.

### Staying reachable

- The coordinator keeps itself idle: its own work beyond a few tool calls
  goes to subagents or background commands, so a child's note wakes it
  promptly.
- On every wake (a user message or a side-sessions event) it first runs
  `list_sessions {"linked": true}` and briefs any child newly in
  `needs_input` or `failed`, even if no note came. This is how a child stuck
  on a prompt is caught: at the coordinator's next wake, not by polling.
- It never schedules wake-ups or loops to watch children.

### Done, archive and verify

On a child's `done` report the coordinator, in order:

1. checks the child's worktree has no uncommitted changes (`git status
   --porcelain` is empty) and its branch is pushed; if not, it sends the
   child back to finish, and archives nothing;
2. merges the child's branch into the integration branch
   (`integrate.py merge`, below); on a failing check or a conflict it does
   not archive, and sends the child the failure to fix (a conflict that is
   only mechanical it resolves itself);
3. archives the child with `archive_session`;
4. removes the child's worktree if the app kept it (the app's worktree
   clean-up, else `git worktree remove` when `git status` there is clean),
   and deletes the child's branch locally and on the remote;
5. runs `integrate.py verify-clean --branch <child branch> --worktree
   <path>`, which must exit 0;
6. reports the child in the next table as "archived, clean" with the
   verify result.

It never archives, removes or deletes anything with uncommitted changes or
commits not in the integration branch; it asks the user instead. Archiving
is reversible; the rule in `plugin/rules.md` is the user's standing yes for
it, replacing a per-session ask.

### Integration branch

- At the first child's `done` (or at start, when the coordinator expects to
  merge), `integrate.py start --name <batch>` creates
  `integration/<batch>` from `origin/main` in
  `.worktrees/integration-<batch>` and pushes it with upstream.
- `integrate.py merge --name <batch> --branch <child> --check "<cmd>"`
  merges with `--no-ff`, runs each `--check` command in the integration
  worktree, and on a failure aborts or resets the merge so the branch is
  left as before; it pushes only after the checks pass. The check commands
  come from the repo's `CLAUDE.md`/`AGENTS.md` test and lint lines.
- Children stay independent: they do not merge the integration branch
  into theirs unless the coordinator sends one back to fix a conflict.

### Release

When every child is merged, archived and verified:

1. `git merge origin/main` into the integration branch (never rebase), run
   the checks, push;
2. open one PR from `integration/<batch>` to `main`, bind it to the session
   and turn on Auto-fix (workspace rules);
3. run `agent-kit:review` when the batch has a spec, else the
   `code-review` skill, and fix what it finds;
4. run `agent-kit:capture-learnings` on the integration branch;
5. **stop** with one message: the PR link, CI state, what is in it (one line
   per child) and "ready for you to merge and deploy".

After the user merges it, the coordinator removes the integration worktree
and deletes the branch (`superpowers:finishing-a-development-branch`).

### The integration script

`plugin/scripts/integrate.py`, standard library only, run from the main
checkout (`--repo` defaults to the current directory):

- `start --name N [--base origin/main]`: fetch; create the worktree and
  branch; refuse if the branch exists (exit 2, message names it); push with
  upstream unless `--no-push`.
- `merge --name N --branch B [--check CMD]... [--no-push]`: fetch `B` from
  the remote when it is not local; merge `--no-ff -m "integrate: <B>"`;
  on conflict, `git merge --abort` and exit 3 listing the conflicted files;
  run each check in the worktree, and on failure `git reset --hard` to the
  pre-merge commit and exit 4 with the failing command and its last 40
  output lines; else push and print `merged <B> <sha>`.
- `status --name N`: print each branch merged into `integration/N` beyond
  its base (from `git log --first-parent --merges`), one per line.
- `verify-clean --branch B [--worktree P]`: exit 0 only when `P` (if given)
  is absent from `git worktree list` and from disk, `B` does not exist
  locally and `git ls-remote --heads origin B` is empty; else exit 1 and
  print each leftover.

Where the plugin root is not available (lite, other agents), the playbook
gives the equivalent git commands next to each script call. In
`coordinating.md`, every `integrate.py` call, `<plugin root>/scripts/`
path and mention of `/ship-many` or `/parallel` sits inside
`<!-- full-only -->` marks, with a `lite-only` block giving the plain git
equivalent (or nothing, for the command mentions), so
`build-lite.py --check` passes and the lite copy names no kit script.

### Rule change

`plugin/rules.md` "Coordinating sessions" gains one bullet, about two
lines: the coordinator follows `references/coordinating.md` (resolved
against the plugin root, like every reference the rules name; in `lite/`
that is the lite plugin root, two folders above
`skills/workspace-rules/SKILL.md`): a status table
and Needs-you briefs in every update, stays idle to hear children on time,
archives done children and verifies their clean-up, and merges their
branches into one integration branch whose PR the user merges, the last
two without asking. The workspace
rules inject must stay at most 9,500 characters (the existing test; 9,243
today), so the bullet is at most 250 characters; if the inject still goes
over, shorten the wording of the "Parallel mode" section's coach bullet
first; other
text in the file may be shortened to fit, without changing a rule.

### ADR

ADR 0068, "Coordinators brief on time, archive done children and integrate
them into one branch" (amends 0066): records the footer, the stop-at-PR
release, archiving as standing yes, and children opening no PR. The number
assumes ADR 0067 (open PR 96) lands first; take the next free number at
merge time.

## Decisions

- **Approach:** a playbook reference plus a merge script (the user picked
  it over rules-only, which does not fit the 9,500-character rules budget,
  and over stretching `/parallel`'s goal branch, which is built around
  Agent Teams).
- **Updates live in the coordinator's conversation** (user, 2026-12-05).
- **The coordinator stops at the integration PR**; the user merges to
  `main` and deploys (user, 2026-12-05).
- **Autonomous merging and archiving are standing instructions** (user,
  2026-12-05). They override the desktop app's default of asking before
  merging a child's branch or archiving a child.
- **Children are never started with `/ship`, `/ship-fast` or `/ship-many`**
  (agent's call, from the user's ask that all work merges into one branch
  first): their own PR or merge flow would bypass the integration branch.
- **Children open no PR of their own** (agent's call: one PR per batch is
  what the integration branch is for). Conflicts with today's practice,
  where children each open a PR to `main`.
- **ADR 0066's "carry on with the reversible answer" stays**; a child ends
  its turn only on a question with no reversible answer (agent's call,
  keeps 0066).
- **No polling, only check-on-wake** (forced by the app's rules).
- **The script resets a failed merge** so the integration branch is green
  at every pushed commit (agent's call).

## Success criteria

| # | Criterion | Check | Command | Pass | When |
|---|---|---|---|---|---|
| 1 | `integrate.py` on temporary repos with a bare remote: `start` creates the worktree and pushed branch and refuses an existing one (exit 2); `merge` merges `--no-ff` and pushes; a conflict exits 3 leaving no merge in progress; a failing `--check` exits 4 and leaves the branch at its pre-merge commit, unpushed; `status` lists merged branches; `verify-clean` exits 1 naming a leftover worktree, local branch or remote branch, and 0 when all are gone | test | `pytest tests/test_integrate.py` | exit 0 | before merge |
| 2 | `plugin/references/coordinating.md` has the eight sections named in Scope, the footer's `Status:` states, the Needs-you template, the "cannot approve prompts" line and the verify-clean step; `plugin/rules.md`'s "Coordinating sessions" names `references/coordinating.md`, outside every full-only mark; `lite/` carries the playbook and the bullet, and the lite copy contains no `integrate.py` | test | `pytest tests/test_coordinating_playbook.py` | exit 0 | before merge |
| 3 | The workspace rules inject stays at most 9,500 characters | test | `pytest tests/test_workspace_rules_inject.py` | exit 0 | before merge |
| 4 | Given a fixture of linked sessions (one `needs_input`, one child report `needs-user`, one `done`, one `working`), the coordinator's reply has exactly one Needs you block, above the table, with both waiting children, each with a session link, options and a recommendation, and a table row for all four | eval | `claude plugin eval plugin --case "coordinator-brief" --no-publish --trust-plugin --scaffold --ablation none` | all runs pass (threshold 1.0) | before merge |
| 5 | ADR 0068 (or the next free number) and its index row exist, asserted by `tests/test_coordinating_playbook.py`; the build is current; this spec lints clean; full suite and lint pass | test | `pytest tests/test_coordinating_playbook.py`, `python scripts/build-lite.py --check`, `python plugin/scripts/spec-lint.py docs/superpowers/specs/2026-12-05-coordinator-playbook-design.md`, `pytest`, `ruff check plugin tests scripts`, `ruff format --check plugin tests scripts` | all exit 0 | before merge |
| 6 | On the first real coordinator batch after the merge with at least 2 children: every child that reported `needs-user` appears in a Needs you block in the coordinator's next message; every done child is archived with `verify-clean` exit 0 recorded; exactly one PR to `main` for the batch | measure | the coordinator's transcript and `gh pr list --state all --base main --json headRefName` in that repo, filtered to `integration/<batch>` | all three hold | after merge: after 1 coordinator batch |
