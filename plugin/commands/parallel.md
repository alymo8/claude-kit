---
description: Use to build one goal as two or three parallel lanes (experimental, Claude Code Agent Teams) - this session becomes the coordinator, gates the spec and plan, splits the work into lanes in their own worktrees, merges each verified item into a goal branch, and releases it to main the /ship way
argument-hint: "<spec path | goal text> | continue [<name>] [checks: all pass | fail <n> <what I saw>]"
disable-model-invocation: true
---

Run one goal as a coordinator plus 2 or 3 lanes. Parse `$ARGUMENTS`: a
first token `continue` resumes a run (step 10), optionally followed by a
run name and a `checks:` answer; else a first token naming an existing
`*.md` file is the spec; else the whole text is the goal text.

Parallel mode is experimental and works in Claude Code only (Agent Teams).
Invoking `/parallel` is the user's approval for everything below, the
release's squash-merge included, except the stops named here. This is the
workspace rules' "Coordinating sessions" section applied to lanes: this
session, the coordinator, is the only session that talks to the user. The
routing rules are in `${CLAUDE_PLUGIN_ROOT}/references/parallel-questions.md`:
read it at step 8 and before every reply to the user.

Where `${CLAUDE_PLUGIN_ROOT}` is not expanded, use the plugin root stated in the kit map, else `~/.claude/skills/agent-kit`, in its place.

The coordinator runs in the main checkout (`<repo-root>`), never inside a
worktree, and never implements a lane item. `<goal>` below is the run's
goal worktree (Run names). Run every goal-branch git command as
`git -C <goal> ...` and every lane command as `git -C <lane worktree> ...`.
Commit coordination-file edits on the goal branch as soon as each batch
is done (after step 6, after each merge's `RUN-LOG.md` row, after each
round of question routing); lanes see them by merging the goal branch.

## Run names

Several goals can run at once in one checkout, one coordinator session
each. Every new run is goal-scoped; a legacy run (started before
goal-scoped names) keeps the legacy layout until it is released.

| Name | Goal-scoped run | Legacy run |
|---|---|---|
| `<goal>` | `<repo-root>/.worktrees/goal-<name>` | `<repo-root>/.worktrees/goal` |
| Goal branch | `goal/<name>` | `goal/<name>` |
| `<lane worktree>` | `<repo-root>/.worktrees/<name>-<lane>` | `<repo-root>/.worktrees/<lane>` |
| `<lane branch>` | `lane/<name>/<lane>` | `lane/<lane>` |
| `<teammate>` | `<name>-<lane>` | `<lane>` |
| `<gate log>` | `<repo-root>/.claude/gate-log/task-completed-<name>.jsonl` | `<repo-root>/.claude/gate-log/task-completed.jsonl` |

`<lane>` is `a`, `b` or `c`. A **goal worktree** is a worktree at
`.worktrees/goal-<name>` whose checked-out branch is `goal/<name>` (read
branches from `git worktree list --porcelain`), or the legacy
`.worktrees/goal`, known by its folder alone. A `goal-*` folder on another
branch (a lane on `lane/goal-x/a`, a `/ship` worktree on `feat/goal-x`) is
not one. `<session id>` is the first 8 characters of `${CLAUDE_SESSION_ID}`.

## Stops

Before the release, the run stops only for these and for step 4's design
questions and spec approval (below). Each stop ends the turn with its one
line; the files hold the state.

- An Agent Teams switch is missing: step 1's launch line.
- A run of this goal is in progress (step 3): `/parallel continue <name>`.
- `git fetch origin` fails.
- The spec gate fails: report the gate record's Open items.
- The plan gate returns `fail`, or holds an irreversible plan-introduced
  decision: report them as questions.
- No split (step 6): recommend `/agent-kit:ship <spec>`.
- The `lane-worker` agent type is not available (step 7): "restart with
  `/parallel continue <name>`", with this run's name.
- A lane worktree or branch already exists and is not this run's (step 7).
- `/parallel continue` (step 10) finds no run: "no run in progress"; no
  run named `<name>`; several runs and no name: list each as
  `/parallel continue <name>`; or cannot tell which run owns `lane/a`...:
  list the runs.

Writing a spec from goal text may stop to ask the user the decisions the
design needs (step 4). After a passing spec gate, always stop for the
user's one-line approval of its verdict and key decisions, asked in the
"Waiting on you" block (step 4; ADR 0015). In the release, `/ship`'s Stop
rules apply, with the handoff of `goal/<name>` written by the
`agent-kit:handoff` skill.

## Steps

1. **Setup check.** Through the shell, check that
   `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS` and `CLAUDE_CODE_ENABLE_TODO_TOOLS`
   are both `1`. If not, print the launch line for the session's shell and
   stop, with `<command>` the command as invoked (`/parallel` or
   `/agent-kit:parallel`) and `<arguments>` the same arguments:
   - PowerShell: `$env:CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS='1'; $env:CLAUDE_CODE_ENABLE_TODO_TOOLS='1'; claude "<command> <arguments>"`
   - POSIX: `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1 CLAUDE_CODE_ENABLE_TODO_TOOLS=1 claude "<command> <arguments>"`

   Without the second switch teammates have no task tools, never mark
   tasks complete, and the done gate never fires.
2. **Pre-flight.** Confirm the session is in the main checkout, then
   `git fetch origin`. Never check or stop for local `main`'s state: the
   goal branch is cut from `origin/main` (ADR 0013).
3. **Goal branch.** Choose `<name>`: with a spec path, the spec's slug by
   `/ship --full` step 2's rule; with goal text, its first five words, lowercased,
   ASCII letters and digits only, joined by `-`, at most 40 characters. If
   a run named `<name>` or `<name>-<n>` is live (a goal worktree or a
   branch-only run, step 10), stop with "a run of this goal is in progress:
   `/parallel continue <name>`", with that run's name. Otherwise add `-2`,
   `-3`, ... while `goal/<name>` exists locally or on `origin`,
   `.worktrees/goal-<name>` or any `.worktrees/<name>-<lane>` exists, or a
   local branch `lane/<name>` (git cannot hold it beside `lane/<name>/a`)
   or `lane/<name>/<lane>` is left over. Run
   `git worktree add <repo-root>/.worktrees/goal-<name> -b goal/<name> origin/main`.
   When another goal worktree exists, say in one line which goals are live
   and that their checks share this machine's CPU, memory and any fixed
   test-database name, then go on.
   In the goal worktree: if `docs/coordination/LANES.md` already exists (an
   earlier run not archived), move `docs/coordination/` except `archive/`
   into `docs/coordination/archive/<today>-unarchived/`; copy `LANES.md`,
   `DECISIONS.md` and `RUN-LOG.md` from
   `${CLAUDE_PLUGIN_ROOT}/templates/coordination/` into `docs/coordination/`.
   In the main checkout: copy the role
   `${CLAUDE_PLUGIN_ROOT}/templates/agents/lane-worker.md` to
   `<repo-root>/.claude/agents/lane-worker.md` only when it is missing (it
   is the same for every run), and add each missing entry of
   `.worktrees/`, `.claude/gate-log/` and `.claude/agents/lane-worker.md`
   to `.git/info/exclude`. Add this session's `Session:` row
   (`${CLAUDE_PLUGIN_ROOT}/references/parallel-runs.md`, "Session rows").
   Commit in the goal worktree:
   `coordinator: start goal/<name>`. If `goal/<name>@{u}` is `origin/main`,
   run `git -C <goal> branch --unset-upstream`.
   Keep the machine awake by `${CLAUDE_PLUGIN_ROOT}/references/parallel-runs.md` "Machine guards".
4. **Spec.** Take the given spec, or write one from the goal text with
   `superpowers:brainstorming` (ask the user only the decisions the design
   needs), saved as `docs/superpowers/specs/<today>-<name>-design.md`.
   Run both gates (here and in step 5) with the goal worktree as the
   repository root, so their records land in the goal worktree, not the
   main checkout.
   Always run `agent-kit:spec-gate` on it, even when the spec already has a
   valid gate record: never reuse a record as `/ship --full` step 0's
   `--verify-record` does, since invoking `/parallel` is not a spec
   approval. Do not write after-merge follow-up entries now:
   `/ship --full` step 7 writes them in the release. Write and commit the spec and
   its gate record (`docs/superpowers/gates/`) in the goal worktree, never
   in the main checkout. A given spec or gate record missing from
   `origin/main` or differing from it is copied into the goal worktree and
   committed there; then remove its untracked copy from the main checkout
   only if identical to the committed one, as `/ship --full` step 2 does. Then
   always stop for the user's one-line approval of the gate's verdict and
   key decisions, asked in the reply's "Waiting on you" block like any
   other owner question: Facts are the verdict and key decisions; Options
   are (a) approve, (b) change something, named; then your recommendation.
   Log it as the `RUN-LOG.md` Owner row
   `Asked: approve the spec gate's verdict and key decisions` (In block
   `yes`). On approval, add the Owner row
   `Spec approved: "<the user's words>"` (In block `yes`), commit both rows
   in the goal worktree, and go on to step 5.
5. **Plan.** Write the plan with `superpowers:writing-plans` to
   `docs/superpowers/plans/<today>-<name>.md`, then run
   `agent-kit:plan-gate`, both with the goal worktree as the repository
   root. Handle `pass-with-decisions` as `/ship --full` step 3's
   (3a) to (3e) in `${CLAUDE_PLUGIN_ROOT}/references/ship-full.md`: approve the
   decisions yourself (ADR 0036); an irreversible one is a stop. There is
   no ledger yet, so (3d)'s `Ruling:` line goes in `RUN-LOG.md` Incidents
   as `- <time> Ruling: <record>, <n> decisions approved - rule proposed:
   none`. Commit the plan, its gate record and that row in the goal
   worktree.
6. **Lanes.** Split the plan's tasks into 2 or 3 lanes by files touched: no
   file is owned by two lanes. A file several lanes need (report assembly,
   an index, a registry) is owned by one lane and touched as that lane's
   last item, after the items it depends on are merged; the coordinator
   owns no product files. Use 2 lanes unless the plan has three
   file-disjoint groups of at least 3 tasks each. If it has no two
   file-disjoint groups of at least 2 tasks each, spawn nothing and stop
   with a one-line recommendation to run `/agent-kit:ship <spec>` instead.
   Lane names are `a`, `b`, `c`. Fill in `LANES.md`: each lane's
   `**Worktree:**` (the absolute `<lane worktree>`), Owns, Must not touch
   and Items, the pool, and `## Checks` with the repo's full checks, one
   command per line, forward slashes, no shell (pipes, `&&`, redirects).
   Mark checks-first items and write `Needs Docker: yes` by
   `parallel-runs.md` "Checks-first items" and "Machine guards".
   A file moved to another lane later gets the reassignment note in the
   receiving lane's Owns:
   `<path> (reassigned from <lane> <YYYY-MM-DD HH:MM>: <why>)`, before any
   lane is told. Commit at once.
7. **Spawn.** If the `lane-worker` agent type is not available to this
   session (agent definitions may load only at session start), say so and
   stop with "restart with `/parallel continue <name>`". For each lane: create
   `docs/coordination/STATUS-<lane>.md` from the `STATUS.md` template and
   commit it on the goal branch, then run
   `git worktree add <lane worktree> -b <lane branch> goal/<name>`; if
   `<lane worktree>` or `<lane branch>` already exists, stop with "it
   already exists and is not this run's", naming it. Add one task per
   lane item to the shared task list. A `(checks first)` item's task
   subject ends with `(checks first)` (`parallel-runs.md`, "Checks-first
   items"). Spawn one teammate per lane from
   the `lane-worker` agent type, named exactly `<teammate>`: the done gate
   finds the goal and the worktree by the event's `teammate_name`. Each
   spawn prompt names the lane, the absolute `<lane worktree>`, the
   absolute path of `references/parallel-questions.md`, the skills
   `superpowers:test-driven-development`,
   `superpowers:systematic-debugging` and
   `superpowers:verification-before-completion` (a definition's skills are
   not applied to teammates), and the model: Opus for lanes with data-model
   or numerical work, else Sonnet (the prompt overrides the role's
   default).
8. **Run loop.** Read the reference now. On each `verified: <item> <sha>`
   message:
   - Review the diff, then merge that `<sha>`, never a later branch tip:
     `git -C <goal> merge --no-ff -m "<lane>: merge <item> <sha>" <sha>`.
   - Run every `## Checks` command in the goal worktree, after
     `parallel-runs.md` "Machine guards" (`docker info`, `hold checks`, keep-awake).
   - List the files changed with `git -C <goal> diff --name-only HEAD^1 HEAD`
     and add the `RUN-LOG.md` Merges row: Owned `yes` when all are inside
     the lane's owned files, `reassigned: <path>` when a `LANES.md` note
     allowed it. Commit.
   - A red check sends the failure back to the lane, and nothing else
     merges until it is green. An `expected red` merge (`parallel-runs.md`,
     "Checks-first items") blocks nothing. Once the checks are green or
     expected red, tell the other lanes to sync.

   This merge-time check is the gate. The hook's log `<gate log>` is an
   early warning only; also read new lines of
   `<repo-root>/.claude/gate-log/task-completed.jsonl` with
   `"goal": null` (a teammate no live goal claims, such as a misnamed
   lane). Read each lane's STATUS file from its lane worktree. Route every
   question by the reference; record cross-lane engineering decisions in
   `LANES.md` "Common rules" as `- Decided <YYYY-MM-DD>: <decision> (<why>)`.
   Spare work goes to the pool: write the owner in "Claimed by" before
   messaging that lane, and message only that lane. An idle lane takes a
   pool row; if none fits, move one pending item to it, rewriting both
   lanes' owned files in `LANES.md` first.
9. **Owner turns.** Every reply to the user ends with at most one "Waiting
   on you" block, in the reference's shape. Log each question put to the
   user and each user reply as a timestamped row of `RUN-LOG.md`'s Owner
   table, In block `yes` or `no`.
10. **Pause and continue.** On "pause": tell each lane to pause; each lane
    commits verified work, puts the rest in one `WIP: ... - do not merge`
    commit and makes its STATUS "Current" true. Then merge the last
    verified sha of each lane (never the WIP commit), run every `## Checks`
    command in the goal worktree as step 8 does, write a "Paused" note
    with the next steps into `LANES.md` "Current state", and commit.

    On `/parallel continue [<name>]`, first find the run by
    `${CLAUDE_PLUGIN_ROOT}/references/parallel-runs.md` "Finding a run".
    Copy `${CLAUDE_PLUGIN_ROOT}/templates/agents/lane-worker.md` to
    `<repo-root>/.claude/agents/lane-worker.md` when it is missing (another
    run's release may have removed it), and add this session's `Session:`
    row (step 3 adds it when the first case below finishes step 3).
    Request keep-awake again; checks run on a pause follow
    `parallel-runs.md` "Machine guards" as step 8 does. Then
    read `LANES.md`, every STATUS "Current", `DECISIONS.md`, `RUN-LOG.md`
    and the handoff of `goal/<name>` if one exists, and resume without
    asking the user what the goal is. Find where from the files:
    - No commit on the goal branch beyond `origin/main`: finish step 3 in
      the existing goal worktree from its "In the goal worktree" sentence
      on (no name choice, live-run check or `git worktree add`).
    - No spec: step 4. A gated spec with no `Spec approved:` Owner row in
      `RUN-LOG.md`: stop again for the user's approval (end of step 4). No
      plan gate record: step 5. `LANES.md` still holding the template's
      lane placeholders: step 6.
    - No `LANES.md` but a `docs/coordination/archive/<date>-<name>/`
      folder not on `origin/main`: the release; resume `/ship` from the
      step the `goal/<name>` handoff names.
    - Otherwise step 8: re-add a missing `<lane worktree>` from
      `<lane branch>`
      (else from the goal branch), recreate a missing `STATUS-<lane>.md`
      from the template, and re-add one shared-task-list task per open
      item. Check that the `lane-worker` agent type is available (else
      step 7's restart stop), then respawn the lanes with open items as
      `<teammate>`, as in step 7 (in-process teammates do not survive a
      restart).

    Apply a `checks:` answer as `/ship --full` step 8b does.
11. **Release.** When every lane item is merged and `LANES.md`'s
    `## Expected red` is empty (`parallel-runs.md`, "Checks-first items"),
    shut down every teammate still running, run the full checks on the goal
    tip (after `docker info` when `Needs Docker: yes`, "Machine guards"),
    then run `/ship`
    steps 5 to 11: from
    `${CLAUDE_PLUGIN_ROOT}/references/ship-full.md` its Stop rules, Git lock retry,
    Frozen check and steps 5 to 7, and from
    `${CLAUDE_PLUGIN_ROOT}/references/ship-finish.md` steps 8 to 11, with
    the goal worktree as the feature worktree. There:
    - The run ledger is the goal plan's SDD workspace in the goal worktree
      (`superpowers:executing-plans`' setup, as `/ship` uses).
    - `feat/<slug>` reads as `goal/<name>`, `<slug>` as `<name>`.
    - Before step 5's first push, one archive commit moves
      `docs/coordination/` except `archive/` into
      `docs/coordination/archive/<today>-<name>/`, adds `merges.txt` there
      (the output of
      `git log --first-parent --merges --name-only --format="%H %s" origin/main..goal/<name>`)
      and fills the archived `RUN-LOG.md` results table with the values at
      that point.
    - The first push is `git -C <goal> push -u origin goal/<name>`.
    - Step 9 brings the goal branch up to date with `git merge origin/main`
      and a plain push, never a rebase and force push; the merge commit
      touches files, so step 8b's stop fires again when the plan has checks
      for the user.
    - Make the CI, review and late-check fixes yourself in the goal
      worktree: the rule that you own no product files ends once every lane
      item is merged.
    - Clean-up also removes each `<lane worktree>` and each `<lane branch>`,
      and removes `<repo-root>/.claude/agents/lane-worker.md` only when no
      other run remains: no goal worktree other than this run's and no
      branch-only run (step 10).
12. **Report.** Start the final message with `/ship --full` step 12's status line,
    then the results table: items merged, owner replies, owner active
    minutes and cost from
    `python "${CLAUDE_PLUGIN_ROOT}/scripts/token-report.py" --parallel --from <start> --to <merged>`,
    the run's window, summed over this run's sessions only
    (`${CLAUDE_PLUGIN_ROOT}/references/parallel-runs.md`, "A run's cost"),
    and
    the incidents with the rule proposed for each; name the window in the
    results line. Then the rest of
    `/ship --full` step 12's report.
