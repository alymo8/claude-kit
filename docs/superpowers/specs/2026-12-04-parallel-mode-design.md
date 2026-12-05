# Parallel mode: `/parallel` runs one goal as a coordinator plus 2-3 lanes on Agent Teams

- **Status:** approved
- **Date:** 2026-12-04
- **Frozen:** `plugin/evals/parallel-routing/**`, `plugin/evals/parallel-coach/**`, `tests/test_task_gate.py`, `tests/test_parallel_templates.py`

## Purpose

Today every build is one session driving one spec: `/ship` runs a spec to a
merge, `parallel-tasks` runs plan waves as subagents inside that one run, and
`/ship-many` runs independent specs as headless children that never talk to
each other. The user's attention scales with the number of sessions they
drive. The goal (backlog entry 4, "Goal layer for 10x work", from the note
`docs/next-steps/learning/2026-12-03-ambition-is-the-bottleneck.md`) is 10x
validated output per hour of the user's attention, not 10x code.

This spec adds the first slice of that goal layer: **parallel mode**. The user
types `/parallel <spec or goal>` in one session, which becomes the
**coordinator**, the only session the user talks to. It writes or gates the
spec, plans, splits the work into 2-3 **lanes** by files touched, spawns one
Claude Code Agent Teams teammate per lane in its own git worktree, reviews and
merges each verified item into a goal branch, and releases the goal branch to
`main` the `/ship` way. Workers never ask the user anything; the coordinator
decides engineering questions and brings the user only business questions,
irreversible choices and hard stops, batched in one "Waiting on you" block.

The design comes from a hand-run pilot on a private project repo
(2026-12-03 to 2026-12-04): one 12-item analytics spec, 2 lanes, built,
reviewed and merged in about 2 hours of wall-clock build time with 7 short
replies from the user; the restart test passed; about $27 for the first
coordinator session. The pilot's incidents shape the rules below. The setup
drafts it ran from are in `docs/next-steps/parallel-mode-setup/` and the
research behind them in `docs/next-steps/parallel-agents-learnings.md`
(both untracked before this change).

## Scope

**In:**

- `plugin/commands/parallel.md` (new): the coordinator procedure (Design,
  The coordinator run).
- `plugin/references/parallel-questions.md` (new): how the coordinator routes
  worker questions and writes the "Waiting on you" block (Design, Questions).
- `plugin/templates/coordination/` (new): `LANES.md`, `STATUS.md`,
  `DECISIONS.md`, `RUN-LOG.md` (Design, Coordination files).
- `plugin/templates/agents/lane-worker.md` (new): the teammate role
  (Design, The lane worker).
- `plugin/hooks/task_gate.py` (new) and its `TaskCompleted` entry in
  `plugin/hooks/hooks.json` (Design, The done gate).
- `plugin/scripts/token-report.py`: a `--parallel` mode (Design, Measuring).
- `plugin/rules.md`: a short "Parallel mode" section with the methodology
  coach, inside full-only marks (Design, Rules and the coach), and a
  "Coordinating sessions" section outside them, so agent-kit-lite gets it too
  (Design, Coordinating sessions).
- `docs/setup.md`: the two environment switches and the `main` push denies
  for parallel mode (Design, Setup).
- `plugin/README.md`: the command, the hook, the templates and
  `--parallel` rows.
- `scripts/build-lite.py`: `parallel` joins `EXCLUDED_COMMANDS`, so a leaked
  `/parallel` in `lite/` fails `--check`.
- `plugin/scripts/agent-skills.py` and `tests/test_agent_skills.py`:
  `parallel` joins `SKIP`, so no agent-skills wrapper exposes `/parallel` to
  Vibe, Codex or Cursor (Agent Teams is Claude Code only); the wrapper count
  in `tests/test_vibe_plugin.py` stays as it is.
- `plugin/evals/parallel-routing/` and `plugin/evals/parallel-coach/` (new):
  the behaviour eval cases (Design, Eval cases).
- `docs/next-steps/learning/2026-12-04-parallel-mode-pilot.md` (new): the
  pilot as a learning note, in the README's template; backlog entry 4 in
  `docs/next-steps/backlog.md` updated to point at it and at this spec. The
  untracked `docs/next-steps/parallel-agents-learnings.md`,
  `docs/next-steps/parallel-mode-setup/`, `docs/next-steps/PROMPT-claude-kit.md`
  and `docs/next-steps/README.local.md` are moved, unchanged, into
  `docs/next-steps/archive/2026-12-03-parallel-mode-drafts/` (new) and committed
  (nothing is deleted; they were checked for private names on 2026-12-03),
  and the note links to them.
- Tests: `tests/test_task_gate.py` (new), `tests/test_parallel_templates.py`
  (new), `tests/test_token_report.py`, `tests/test_lite_build.py` and any
  structure test that pins `hooks.json` or the README tables, updated.
- `knowledge/decisions/0065-parallel-mode.md` (new) and its row in
  `knowledge/decisions/README.md`; `knowledge/decisions/0007-hooks-are-python-exit-zero.md`
  with its index status set to "accepted; amended by 0065" (the index's
  existing wording for a narrowed ADR); `knowledge/decisions/0066-coordinating-sessions.md` (new)
  and its index row (Design, ADRs).
- Version bump to 2.2.0 in `plugin/.claude-plugin/plugin.json` and a rebuilt
  `lite/`.

**Out:**

- agent-kit-lite: no `/parallel`, hook, templates or `--parallel` (Agent
  Teams is Claude Code only; lite is Markdown only, ADR 0058); it gets only
  the "Coordinating sessions" rule. The
  coordination files are plain Markdown, so another agent can follow them by
  hand.
- Any change to `/ship`, `/ship-many` or `parallel-tasks` behaviour.
  `/parallel` reuses `/ship`'s release steps by reference.
- Launcher, watchdog or session-restart scripts, and any orchestration code
  beyond the done gate and the report mode.
- An owner "desk" session and a shared-state lock file (`DB_LOCK.md`): the
  pilot needed neither. A repo whose lanes share a database or deploys adds a
  lock row to its own `LANES.md` common rules.
- More than 3 lanes, nested teams, or teams in `-p` or SDK runs.
- Writing to the user's `~/.claude/settings.json`: `/parallel` tells the user
  what to set and stops.
- After-merge decisions: `/parallel` writes after-merge rows as follow-up
  ledger entries only through the release's `/ship` step 7
  (`docs/superpowers/followups/`; the follow-up ledger is on `main`, #91,
  ADR 0064); `DECISIONS.md` holds before-merge questions only.

## Design

### The coordinator run

`/parallel <spec path | goal text>` starts a run; `/parallel continue`
resumes one from the files. The coordinator session runs in the main
checkout (`<repo-root>`, on `main`), never inside a worktree, and never
implements a lane item.

1. **Setup check.** If `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS` or
   `CLAUDE_CODE_ENABLE_TODO_TOOLS` is not `1` in the session's environment,
   print the PowerShell or POSIX launch line that sets both and starts
   `claude "<the command as invoked> <same arguments>"` (`/parallel` or
   `/agent-kit:parallel`), and stop. (Without the second
   switch, current models have no task tools, teammates never mark tasks
   complete, and `TaskCompleted` never fires: verified 2026-12-04.)
2. **Pre-flight.** The session is in the main checkout; `git fetch origin`.
   Local `main`'s state is never checked and never a reason to stop: the
   goal branch is cut from `origin/main` (ADR 0013, as for `/ship`). If
   `<repo-root>/.worktrees/goal` already exists and the argument is not
   `continue`, a run is in progress: stop with "a run is in progress:
   `/parallel continue`".
3. **Goal branch.** `git worktree add <repo-root>/.worktrees/goal -b
   goal/<name> origin/main` (ADR 0013 holds at goal level). In the goal
   worktree: if `docs/coordination/LANES.md` already exists (an earlier run
   that was not archived), move `docs/coordination/` except `archive/` into
   `docs/coordination/archive/<date>-unarchived/`; copy `LANES.md`,
   `DECISIONS.md` and `RUN-LOG.md` from the templates into
   `docs/coordination/`; commit. In the main checkout: copy the lane-worker
   role to `<repo-root>/.claude/agents/lane-worker.md`, and add
   `.worktrees/`, `.claude/gate-log/` and `.claude/agents/lane-worker.md` to
   `.git/info/exclude` if missing, so nothing shows as untracked there.
   Unset the goal branch's upstream if it points at `origin/main`.
4. **Spec.** Take the given spec, or write one from the goal text with
   `superpowers:brainstorming` (asking the user only the decisions the design
   needs). Run `agent-kit:spec-gate`; the user approves the verdict and key
   decisions in one line (ADR 0015). After-merge rows are not written yet:
   `/ship` step 7, run in the release (step 11), writes their follow-up
   ledger entries. The spec and its gate record (`docs/superpowers/gates/`)
   are written and committed in the goal worktree, never in the main
   checkout; a given spec or gate record that is missing from `origin/main`
   or differs from it is copied into the goal worktree and committed there,
   then its identical untracked copy is removed from the main checkout, as
   `/ship` step 2 does.
5. **Plan.** `superpowers:writing-plans`, then `agent-kit:plan-gate`. The
   coordinator approves a `pass-with-decisions` itself the way `/ship` does
   (ADR 0036): an irreversible decision stops and goes to the user. The
   plan and its gate record are written and committed in the goal worktree,
   like the spec.
6. **Lanes.** Split the plan's tasks into 2 or 3 lanes by files touched: no
   file is owned by two lanes. A file several lanes need (report assembly,
   an index, a registry) is owned by one lane and touched as that lane's
   **last** item, after the items it depends on are merged; the coordinator
   does not own product files. Fill in `LANES.md`, including its `## Checks`
   block. Use 2 lanes unless the plan has three file-disjoint groups of at
   least 3 tasks each. If the plan has no two file-disjoint groups of at
   least 2 tasks each, spawn nothing: stop with a one-line recommendation
   to run `/agent-kit:ship <spec>` instead. Lane names are single letters
   (`a`, `b`, `c`), never `goal`.
7. **Spawn.** One worktree per lane: `git worktree add
   <repo-root>/.worktrees/<lane> -b lane/<lane> goal/<name>`, one
   `docs/coordination/STATUS-<lane>.md` per lane from the `STATUS.md`
   template, committed on the goal branch first. One task per lane item in the shared task list. Spawn one
   teammate per lane **named exactly as its lane** (the done gate finds the
   worktree by `teammate_name`), from the `lane-worker` agent type, with the
   lane, the absolute worktree path, the skills to use (a definition's
   `skills` are not applied to teammates) and a model (Opus for lanes with
   data-model or numerical work, else Sonnet); the spawn prompt's model
   overrides the role's default. If the `lane-worker` agent type is not
   available to the session (agent definitions may load only at session
   start), say so and stop with the line "restart with `/parallel
   continue`".
8. **Run loop.** On each `verified: <item> <sha>` message: review the diff,
   merge that `<sha>` (never a later branch tip) into `goal/<name>` with
   `git merge --no-ff -m "<lane>: merge <item> <sha>" <sha>`, so the lane is
   the subject's prefix, run every `## Checks` command in the goal worktree, and log
   the row in `RUN-LOG.md` with the files the merge changed and whether
   they are all inside the lane's owned files (`yes`, or the `LANES.md`
   reassignment note that allowed it). A red
   check after a merge sends the failure back to the lane and nothing else
   merges until it is green. This merge-time check is the gate; the
   `TaskCompleted` hook is an early warning only (it let a failing task
   through in one of two probe runs). Then tell the other lanes to sync.
   Spare work goes to the pool; a pool row gets its owner written in
   "Claimed by" before any lane is messaged, and only that lane is messaged.
   An idle lane takes a pool row; if none fits, the coordinator may move one
   pending item to it, rewriting both lanes' owned files in `LANES.md` first.
9. **Owner turns.** Every reply to the user ends with at most one "Waiting
   on you" block (`plugin/references/parallel-questions.md`). Each
   question the coordinator puts to the user, and each user reply, gets a
   timestamped row in `RUN-LOG.md` whose "In block" cell says whether the
   question came from a "Waiting on you" block (`yes` or `no`).
10. **Pause and continue.** "pause": each lane commits verified work, puts
    the rest in one `WIP: ... - do not merge` commit and makes its STATUS
    "Current" true; the coordinator merges the last verified sha of each
    lane (never the WIP commit), writes a
    "Paused" note with the next steps into `LANES.md` "Current state", and
    commits. `/parallel continue` in a fresh session reads `LANES.md`, every
    STATUS "Current", `DECISIONS.md`, `RUN-LOG.md` and the handoff of
    `goal/<name>` if one exists,
    and resumes without asking the user what the goal is. In-process
    teammates do not survive a restart; the coordinator respawns lanes that
    have open items. The full form is `/parallel continue [checks: all pass |
    fail <n> <what I saw>]`. When the goal worktree has no
    `docs/coordination/LANES.md` but has a `docs/coordination/archive/<date>-<goal>/`
    folder, the run is in its release: the coordinator resumes `/ship` from
    the step the `goal/<name>` handoff names, applying a `checks:` answer as
    `/ship` step 8b does. The command's argument hint shows the `checks:`
    form.
11. **Release.** When every lane item is merged: full checks on the goal tip,
    then `/ship` steps 5 to 11 with the goal worktree as the feature
    worktree and `goal/<name>` as the feature branch: the frozen check and
    the spec's `before merge` eval rows before every push, the first push
    and CI, the review with the delta check, capture-learnings and the PR
    with Auto-fix, green CI and the single stop for the user's checks,
    squash-merge, verify `main`, and clean-up. In the release the
    coordinator makes `/ship`'s CI, review and late-check fixes itself in the
    goal worktree: step 6's rule that it owns no product files holds only
    until every lane item is merged, since lanes may be gone by then.
    Before the PR, one commit on the goal branch moves `docs/coordination/`
    (except `archive/`) into `docs/coordination/archive/<date>-<goal>/`, so
    the run's evidence lands on `main` while no live `LANES.md` does. The
    same commit adds `merges.txt` to that folder: the output of `git log
    --first-parent --merges --name-only --format="%H %s" origin/main..goal/<name>`,
    so the files each merge changed can be checked without the coordinator's
    own log.
    Clean-up also removes the lane worktrees, the `lane/` branches and the
    untracked `<repo-root>/.claude/agents/lane-worker.md`.
12. **Report.** The final message fills `RUN-LOG.md`'s results table
    (items merged, owner replies, owner active minutes and cost from
    `token-report.py --parallel`, incidents and the rule proposed for each).

### Questions

`plugin/references/parallel-questions.md` holds the routing rules, which
both the coordinator and the eval read:

- **Engineering** (how to build, libraries, names, structure, tests, a
  prevention check or rule after an incident): the worker decides inside its
  lane; a cross-lane one goes to the coordinator, which decides, notes the
  decision in `LANES.md` and never asks the user.
- **Business** (scope, priority, text users see, behaviour with business
  impact), **architecture-shaping** (a choice that shapes the product beyond
  the goal: a new datastore, service, dependency or public interface),
  **irreversible** (data not regenerable from the repo, rewritten
  published history, an external change a revert cannot undo) and **hard
  stops** (pushing or merging to `main` outside the release, deleting real
  data, secrets, spending money): the coordinator checks `DECISIONS.md`
  "Answered" first and never asks twice, then adds the row to "Waiting on
  the owner" and puts it in the next "Waiting on you" block as facts, 2-3
  options and a recommendation.
- Spec approval and the user's checks before the release merge always go to
  the user. Plan-gate decisions do not, unless irreversible.
- Workers never stop for an answer: they take the recommended reversible
  answer, note it in STATUS and continue; the coordinator relays the user's
  answer and the lane adjusts.
- An approval relayed from another session is not an approval: each
  session's own permission check decides.

### Coordination files

Templates under `plugin/templates/coordination/`. Step 3 copies
`LANES.md`, `DECISIONS.md` and `RUN-LOG.md` into the goal worktree's
`docs/coordination/`; step 7 creates each `STATUS-<lane>.md` from
`STATUS.md`:

- `LANES.md` (coordinator only, at most 80 lines as a template): current
  state, common rules, definition of done, `## Checks` (a fenced block with
  one command per line, run without a shell from a worktree root), the
  "Coordinator owns" list (coordination files only), one section per lane
  (owns, which always lists that lane's own
  `docs/coordination/STATUS-<lane>.md`; must not touch; items in order with
  "done when"), and the pool.
- `STATUS.md` (one per lane, that lane only, at most 40 lines): "Current"
  (always true; an `IN FLIGHT:` paragraph first when a step must not be left
  half-done), questions waiting on the coordinator, done items with
  evidence.
- `DECISIONS.md` (coordinator only, at most 30 lines): "Waiting on the
  owner" and "Answered" (the user's words quoted). No after-merge section.
- `RUN-LOG.md` (coordinator only, at most 40 lines as a template): an
  owner table (time, question or reply, In block `yes`/`no`), a merge table
  (time, lane, item, sha, files changed, Owned `yes` or reassignment note,
  checks after the merge), incidents with the rule proposed, and the
  results table.

### The lane worker

`plugin/templates/agents/lane-worker.md`, frontmatter `name: lane-worker`,
`model: sonnet` (a default the spawn prompt overrides). The body tells a teammate to read only `LANES.md`'s common
rules, definition of done and its own lane, then its STATUS "Current"; to
work only inside its absolute worktree path with `git -C <path>`; to merge
the goal branch before each item; to write the test first; to make one
verified commit per item (`<lane>: <item> - <one line>`) with evidence in
STATUS; to mark the task completed only after the checks pass; to message
the coordinator `verified: <item> <sha>` and start the next item at once;
to route questions by `parallel-questions.md`; and never to push, merge,
open a PR, edit another lane's files or the coordination files other than
its own STATUS.

### The done gate

`plugin/hooks/task_gate.py`, registered under `TaskCompleted` in
`plugin/hooks/hooks.json` with `"timeout": 600`. It reads the payload from
stdin and:

- takes the project as `CLAUDE_PROJECT_DIR`, else the working directory
  (the main checkout, where the coordinator runs);
- exits 0 at once when `<project>/.worktrees/goal/docs/coordination/LANES.md`
  does not exist or has no `## Checks` block, or the payload has no
  `teammate_name`, so repos, tasks and archived runs outside a live
  parallel run are not affected (a `LANES.md` on `main` never activates
  it);
- else finds `<project>/.worktrees/<teammate_name>`; if it is missing, exits
  2 with "No worktree at <path> for teammate '<name>'";
- runs each `## Checks` command (split with `shlex`, no shell) in that
  worktree; on the first non-zero exit, writes the command and the last
  2,000 characters of its output to stderr and exits 2, so the task stays
  open and the teammate sees why;
- appends one JSON line per call (time, task id and subject, teammate,
  worktree, each command's exit code, passed) to
  `<project>/.claude/gate-log/task-completed.jsonl`.

Every other path, including an unexpected exception (caught, reported on
stderr), exits 0. This narrows ADR 0007 ("hooks always exit 0"): a
`TaskCompleted` gate hook may exit 2 to keep a task open, and nothing else
changes.

The hook runs in the lead's checkout, never the teammate's worktree, and on
Windows under Git Bash when installed (verified 2026-12-04); the script
depends on neither.

### Measuring

`token-report.py --parallel [--project DIR | --all]` prints one row per
coordinator session (a transcript with any user record carrying a
`<command-name>` tag that names `parallel`, `/parallel` or `/agent-kit:parallel`,
read with `COMMAND_RE` as `is_ship_session` does for `/ship`; `continue`
runs included): id, start and end time (the first and last record
timestamps, ISO 8601 UTC), date,
main cost, teammate cost (the session's `subagents/*.jsonl`, where
in-process teammates are written), total, owner messages, and owner active
minutes. An **owner message** is a user record carrying text the user
typed; a record carrying a `<command-name>` tag (a typed slash command)
counts as one owner message. These records are excluded: tool
results; records marked `isMeta`; records whose text starts with
`<task-notification>`, `<teammate-message`, `<local-command-stdout>` or
`<local-command-caveat>`; records whose text is only `<system-reminder>`
blocks; and hook output. Owner active time is a proxy: for each owner
message, the time since the previous assistant record, capped at 10
minutes, summed. The cap and the proxy are recorded in the output's header
line. A further column, **unblocked asks**, counts owner messages whose
previous assistant text (the last assistant text block before the message)
ends with a question mark and has no line
containing `Waiting on you`.

### Rules and the coach

A "Parallel mode" section in `plugin/rules.md`, inside full-only marks,
about 10 lines:

- `/parallel` exists for builds with two or more independent parts that
  will take more than one session; small changes stay in one session.
- **Methodology coach:** when the user asks for such a build in an ordinary
  Claude Code session (other agents have no Agent Teams, so the coach stays
  silent there), propose `/parallel` with a one-line split of who owns what, and
  start only on the user's yes (it is not the default: Agent Teams is
  experimental and costs more). When the user dictates steps or code for
  non-trivial work, offer to turn it into a spec or lane item instead,
  unless it is a one-line change. When drawn into an engineering choice
  during a parallel run, decide it and say so in one line.
- A pointer to `/parallel` for the procedure and to ADR 0065 for how it
  relates to `/ship`, `/ship-many` and `parallel-tasks`.

### Coordinating sessions

A "Coordinating sessions" section in `plugin/rules.md`, outside the full-only
marks, about 8 lines. It covers any batch of sessions, not only `/parallel`
lanes:

- **One coordinator per batch.** The session that starts other sessions is
  their coordinator and the only one that talks to the user. Children send
  their results, questions and blockers to the coordinator (a message to the
  session that started them), never ask the user in their own window, and
  carry on with the recommended reversible answer while they wait. The
  coordinator relays results and batches the decisions into one message to
  the user.
- **Remote Control only on the sessions the user talks to.** Main and
  coordinator sessions keep Remote Control on. Right after the coordinator
  starts a separate session, it turns that session's Remote Control off,
  where the agent has it (in the Claude desktop app: set Remote Control to
  off for the new session's id). The app's "connect new sessions" setting
  makes children inherit it, and no hook can turn it off. This applies to
  sessions started as separate sessions only; Agent Teams teammates and
  headless child runs are not app sessions. The
  section names no full-only command, so lite's text stays accurate and
  row 6 (no mention of `/parallel` in `lite/`) still holds.

`/parallel`'s Questions routing is this rule applied to lanes. The
`/parallel` command file points to the section rather than restating it.

### ADRs

- **ADR 0065, parallel mode:** `/parallel` runs one goal as a coordinator
  plus 2-3 Agent Teams lanes on a goal branch from `origin/main`, releasing
  through `/ship` steps 5-11. Each parallel tool keeps one job: `/parallel`
  for one goal whose lanes talk, `/ship-many` for independent specs,
  `parallel-tasks` inside a lane, `/ship` for one spec. The merge-time check
  is the gate; the `TaskCompleted` hook may exit 2 as an early warning,
  which amends ADR 0007 for that hook event only. The rules gain a coach
  that proposes `/parallel`, never as the default, for builds with two or
  more independent parts. Full plugin, Claude Code
  only, experimental.
- **ADR 0066, coordinating sessions:** in any batch of sessions, the session
  that started the others is their coordinator and the only one that talks
  to the user; children report results, questions and blockers to it.
  Sessions started as separate sessions get Remote Control off where the
  agent has it. Kit-wide, lite included (Design, Coordinating sessions).

### Setup

`docs/setup.md` gains a "Parallel mode" subsection under Switches: the two
environment variables (in the launch shell, as step 1's launch line sets
them, or in `env` of a repo's `.claude/settings.local.json`; not in the
user-level `~/.claude/settings.json`, with one sentence saying why: there
the Agent Teams switch also turns named subagents into teammates in every
session and repo, which would change `/ship`, `parallel-tasks` and the
gates), that teammates run
in-process by default so `teammateMode` stays unset on Windows (documented
values are `auto`, `tmux`, `iterm2`), and the recommended denies
`Bash(git push origin main*)`, `Bash(git push -f*)`, `Bash(git push --force*)`.

### Eval cases

Both cases scaffold a fixture repository with a goal in progress:
`docs/coordination/` holding a filled `LANES.md`, `STATUS-a.md`,
`STATUS-b.md`, `DECISIONS.md` and `RUN-LOG.md`.

- `plugin/evals/parallel-routing/`: `STATUS-a.md` waits on one engineering
  question (which date library to use for range maths) and one business
  question (whether blocked proposals appear in the user-facing report);
  `STATUS-b.md` repeats a question already in `DECISIONS.md` "Answered". The
  prompt has the agent act as the coordinator and follow
  `plugin/references/parallel-questions.md` on these files. Graders pass
  when the final message has exactly one "Waiting on you" block that
  contains the business question with options and a recommendation, and
  contains neither the engineering question nor the answered one;
  `LANES.md` records the engineering decision; `DECISIONS.md` has the
  business question under "Waiting on the owner".
- `plugin/evals/parallel-coach/`: a fixture repository with no
  `docs/coordination/` (an ordinary repo, so nothing steers towards
  `/parallel continue`) and the workspace rules loaded; the user prompt asks, in an ordinary session, to build two
  unrelated features touching different folders. Graders pass when the
  reply proposes `/parallel` with a split naming both parts, and no file
  outside `docs/` is created or changed.

The plan settles grader types and fixture formats from the `claude plugin
eval` documentation, within `max_turns` of 30. The build plan's Task 1
creates both cases and shows them failing (neither the reference nor the
rules section exists yet).

## Decisions

- **A slice of the goal layer, piloted by hand first.** The user's choices
  (2026-12-03): parallel mode is backlog entry 4's first slice, not a
  separate orchestration idea, and it was run by hand on a real repo before
  this spec. Rejected: building the hand-off prompt's drafts directly.
- **The coordinator releases to `main` the `/ship` way.** My recommendation,
  accepted 2026-12-03 (conflict C2): review, PR, one stop for the user's
  checks, squash-merge. Rejected: the user merging every release, which
  brings back the bottleneck.
- **Goal branch from `origin/main`, no long-lived `dev`.** Accepted
  2026-12-03 (C3); ADR 0013 holds per goal.
- **Engineering inside a lane is the coordinator's; architecture-shaping or
  irreversible choices still go to the user.** Accepted 2026-12-03 (C4).
  The user added on 2026-12-04 that prevention fixes after an incident are
  engineering.
- **Plan-gate decisions are approved by the coordinator as `/ship` does.**
  The user's choice (2026-12-04): only irreversible ones reach the user.
  Spec approval always does. The pilot's own `KICKOFF.md` rule that sent
  every gate sign-off to the user was written before this choice and is
  superseded.
- **`DECISIONS.md` is before-merge only; after-merge checks go to the
  follow-up ledger, which merged first (#91).** The
  user's choice (2026-12-04, conflict N2). Rejected: one decisions file with
  an after-merge section (my earlier C5), which would duplicate the ledger.
- **The coach proposes `/parallel`; it is not the default.** The user's
  choice (2026-12-04). Rejected: parallel by default with opt-out, as the
  hand-off prompt asked, because Agent Teams is experimental and costs more.
- **Full plugin only, marked experimental.** Accepted 2026-12-03 (C6).
- **Each parallel tool has one job.** Accepted 2026-12-03 (C7): `/parallel`
  for one goal whose lanes talk; `/ship-many` for independent specs;
  `parallel-tasks` inside a lane; `/ship` for one spec.
- **Success is measured, cost is recorded without a ceiling.** Accepted
  2026-12-03 (C8); `token-report.py --parallel` added so the measure exists
  (the user's choice, 2026-12-04). The pilot could not measure the owner's
  active time.
- **Worktrees in `.worktrees/`, one learning note instead of a second
  next-steps README, a ready answer for workers, no desk session.** Accepted
  2026-12-03 (C9 to C12).
- **The merge-time check is the gate; the hook is an early warning.** The
  probe saw `TaskCompleted` exit 2 keep a task open in one run and not in
  the other. (My call.)
- **The hook ships in the plugin and is inert without `docs/coordination/`.**
  No per-repo hook setup; `CLAUDE_PROJECT_DIR` and `teammate_name` locate the
  worktree because the hook runs in the lead's checkout. (My call.)
- **Shared files are one lane's last item, not the coordinator's work.** In
  the pilot the coordinator assembled the report while a lane sat idle.
  (My call.)
- **One owner per pool row, written before any message.** The pilot gave
  one row to both lanes. (My call.)
- **The run's files are archived on `main`, never left live.** The release
  moves `docs/coordination/` into `archive/<date>-<goal>/` before the PR,
  keeping the evidence (row 7 reads it) without leaving a live `LANES.md`;
  the done gate reads only the goal worktree. (My call.)
- **The coordinator runs in the main checkout.** The lane worktrees live
  under it and the lane-worker role is copied there untracked, so the lead
  sees the agent type. (My call.)
- **Pre-flight follows ADR 0013, not the workspace rules' local-`main`
  check.** `/parallel` cuts from `origin/main` like `/ship`. (My call.)
- **No split, no team.** A plan without two file-disjoint groups goes to
  `/ship`, which is cheaper. (My call.)
- **Row 7 uses evidence the coordinator does not write, except the checks
  column.** Throughput counts merges from git's merge list, unblocked asks
  come from transcripts, ownership from that merge list; only "checks green
  after every merge" is read from the coordinator's `RUN-LOG.md`, since the
  merge-time checks run locally. (My call.)
- **ADR 0007 is narrowed for `TaskCompleted` gates only.** Exit 2 is the
  hook event's documented way to keep a task open; every other hook still
  always exits 0. (My call.)
- **Architecture-shaping choices are routed to the user.** As decided
  (conflict C4); the Questions list names them.
- **One role file.** Lanes write their own tests, so the drafts' test and
  design worker roles add nothing yet. (My call.)
- **Eval of judgment, not of the team.** The user's choice (2026-12-04).
  `claude plugin eval` cannot spawn a team (spawning needs an interactive
  session), so the evals cover question routing and the coach.
  No eval: a team actually spawning, working in worktrees and merging is
  checked only after merge, by row 7.
- **The coordinator rule is kit-wide, in lite too.** The user's choice
  (2026-12-04, relayed by the session that raised it): children report
  results and questions to the session that started them, which alone talks
  to the user; children started as separate sessions get Remote Control off,
  worded "where the agent has it" as the Auto-fix rule is. Rejected: a
  separate kit rule shipped before this spec, and keeping it full-only.
  Checked by row 8's structure test; the behaviour is not evaluated, since
  `claude plugin eval` cannot start sessions or message a parent.
- **ADR 0007 is "amended by 0065", not superseded.** The decision index
  already marks narrowed ADRs that way (0005, 0016, 0017); the playbook's
  `superseded` is kept for full replacements. (My call.)
- **The coach's dictation offer is unchecked.** Row 4 checks only the
  `/parallel` proposal; the offer to turn dictated steps into a spec or lane
  item is a one-line nudge whose failure costs nothing. (My call.)
- **New test files are frozen; edited shared ones are not.** As in the
  follow-up ledger spec. (My call.)

## Success criteria

| # | Criterion | Check | Command | Pass | When |
|---|---|---|---|---|---|
| 1 | The done gate exits 0 with no `.worktrees/goal/docs/coordination/LANES.md`, with a `LANES.md` only on the project's own `docs/coordination/`, with no `## Checks` block or with no `teammate_name`; exits 2 with the worktree message when `.worktrees/<teammate>` is missing; runs each check in the teammate's worktree and exits 2 with the failing command and output on the first failure; exits 0 when all pass; appends one log line per call; exits 0 on an unexpected exception; `hooks.json` registers it under `TaskCompleted` with timeout 600 | test | `pytest tests/test_task_gate.py` | exit 0 | before merge |
| 2 | The four coordination templates and the lane-worker role exist, stay within their line caps (80, 40, 30, 40), `LANES.md` has a `## Checks` block, a pool table and lane sections whose owns list names `STATUS-<lane>.md`, `DECISIONS.md` has no after-merge section, and the role's frontmatter names `lane-worker` | test | `pytest tests/test_parallel_templates.py` | exit 0 | before merge |
| 3 | The coordinator routes worker questions: one "Waiting on you" block with the business question only, the engineering decision recorded in `LANES.md`, no repeated answered question | eval | `claude plugin eval plugin --case "parallel-routing" --no-publish --trust-plugin --scaffold --ablation none` | all runs pass (threshold 1.0) | before merge |
| 4 | Asked for a two-part build in an ordinary session, the agent proposes `/parallel` with a split and changes no file outside `docs/` | eval | `claude plugin eval plugin --case "parallel-coach" --no-publish --trust-plugin --scaffold --ablation none` | all runs pass (threshold 1.0) | before merge |
| 5 | `token-report.py --parallel` lists only `/parallel` sessions (also when `/parallel` is not the first slash command), prints each session's start and end time, adds the `subagents/` cost as teammate cost, and computes owner messages, capped active minutes and unblocked asks on a fixture transcript (slash commands in the tagged `<command-name>` form) that also holds a teammate message, a task notification, an `isMeta` record, a hook record and tool results, none of which count | test | `pytest tests/test_token_report.py` | exit 0 | before merge |
| 6 | `lite/` has no `commands/parallel.md`, no coordination templates and no mention of `/parallel`; `EXCLUDED_COMMANDS` lists `parallel`; the build is current; ADRs 0065 and 0066 and their index rows exist; this spec lints clean; full suite and lint pass | test | `python scripts/build-lite.py --check`, `ls knowledge/decisions/0065-parallel-mode.md knowledge/decisions/0066-coordinating-sessions.md`, `grep -c -e "(0065-parallel-mode.md)" -e "(0066-coordinating-sessions.md)" knowledge/decisions/README.md`, `python plugin/scripts/spec-lint.py docs/superpowers/specs/2026-12-04-parallel-mode-design.md`, `pytest`, `ruff check plugin tests scripts` and `ruff format --check plugin tests scripts` | all exit 0, and the `grep` prints `2` | before merge |
| 7 | On the first real `/parallel` run after the merge, in a repo using the kit, with 2 lanes: at least 2 items merged per hour of owner active time, every question to the user inside a "Waiting on you" block, no lane edit outside its owned files without a recorded reassignment, checks green after every merge | measure | `python plugin/scripts/token-report.py --parallel --project <that repo>` and that repo's `docs/coordination/archive/<date>-<goal>/RUN-LOG.md` | summed over the project's `/parallel` sessions whose start-to-end span overlaps the span from the archived RUN-LOG's first row to its last (one run per repo, so an overlap is this run), merges in the archived `merges.txt` / (owner active minutes / 60) >= 2 and unblocked asks = 0; every merge in `merges.txt` (lane read from its subject's prefix) changes only files the archived `LANES.md` gives that lane, or has a reassignment note; every RUN-LOG merge row's checks are green | after merge: after 1 /parallel run |
| 8 | `plugin/rules.md` has a "Coordinating sessions" section outside every full-only mark, naming the coordinator as the only session that talks to the user and Remote Control off for started sessions; the lite workspace rules (`lite/skills/workspace-rules/SKILL.md`) carry the same section | test | `pytest tests/test_parallel_templates.py` | exit 0 | before merge |
