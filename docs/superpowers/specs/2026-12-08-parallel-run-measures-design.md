# Parallel runs measure only the run, merge checks-first items as expected red, and guard the machine

- **Status:** draft
- **Date:** 2026-12-08
- **Frozen:** `tests/test_token_report_window.py`, `tests/test_task_gate_checks_first.py`, `tests/test_parallel_run_measures.py`

## Purpose

The first real `/parallel` run (a 2-lane goal in a private project repo,
2026-12-05 to 2026-12-06, archived as
`docs/coordination/archive/2026-12-06-system-health-metrics-for-production/`
there) missed row 7 of the parallel-mode spec
(`docs/superpowers/specs/2026-12-04-parallel-mode-design.md`). The owner
decided to fix forward on 2026-12-08
(`docs/superpowers/followups/2026-12-04-parallel-mode-7.md`). Two
of row 7's four parts passed (5.9 merges per owner active hour; every merge
inside its lane's files). Two missed, for three reasons this spec fixes:

1. **The measure counts the whole coordinator session, not the run.**
   `token-report.py --parallel` sums a session from its first record to its
   last. The coordinator session kept working after the release (it merged
   an unrelated PR and offered to run `azd provision`), so 3 questions asked
   after the run, none about it, counted as asks outside a "Waiting on you"
   block, and their tokens counted as run cost. ADR 0068 already limits a
   run's cost to its own `Session:` rows; it does not limit a session to the
   run's time.
2. **The merge gate contradicts checks-first plans.** Since ADR 0062 a plan's
   first task writes the checks and shows them failing. `/parallel` step 8
   says a red check blocks every merge until it is green, the lane worker
   commits an item only "when all pass", and the done gate
   (`plugin/hooks/task_gate.py`) keeps a task open while a check fails. A
   checks-first item can satisfy none of these. The run merged its first
   items with "red ... (allowed)", outside the rules.
3. **The machine failed under the run.** The lanes stalled for 600 s and a
   test run hung across an overnight sleep; Docker Desktop stopped after the
   sleep and Postgres went away mid-run; the full suite on the goal tip had
   26 load timeouts while lanes ran their own checks. The run log proposed a
   rule for each.

## Scope

**In:**

- `plugin/scripts/token-report.py`: `--parallel` takes `--from` and `--to`
  (ISO 8601 times) and counts only records inside that window.
- `plugin/hooks/task_gate.py`: a task whose subject ends with
  `(checks first)` has its checks run and logged as today, and exits 0
  whatever they return.
- `plugin/commands/parallel.md`: steps 3, 6, 8, 10, 11 and 12, as below.
- `plugin/references/parallel-runs.md`: "A run's cost" uses the run's window.
- `plugin/templates/coordination/RUN-LOG.md`: the Checks after legend gains
  `expected red`.
- `plugin/templates/coordination/LANES.md`: the item format can mark an item
  `(checks first)`.
- `plugin/templates/agents/lane-worker.md`: the checks-first commit rule and
  the "hold checks" and "resume" messages.
- `knowledge/decisions/0070-parallel-run-measures.md` (new) and its row in
  `knowledge/decisions/README.md`; ADR 0065's row adds "amended by 0070".
- `tests/test_token_report_window.py` (new),
  `tests/test_task_gate_checks_first.py` (new),
  `tests/test_parallel_run_measures.py` (new).
- `docs/superpowers/followups/2026-12-04-parallel-mode-7.md` and
  `docs/superpowers/followups/2026-12-05-parallel-many-goals-4.md`: the
  2026-12-07 evidence, row 7's fix-forward decision and row 4's re-arm,
  recorded by `/follow-ups` and committed with this spec.
- The lite build (`scripts/build-lite.py`), rerun and committed.

**Out:**

- Two lanes running their own full checks at the same time. Each lane still
  runs every `## Checks` command per item; only the coordinator's runs wait
  for idle lanes.
- Measuring past runs again. Row 7 is decided; the new row 5 below measures
  the next run.
- Docker clean-up, which "Docker hygiene" in
  `plugin/conventions/engineering-practices.md` already covers.
- `/ship` and `/ship-many`: they run one session per spec and have no lanes.

## Design

### The run's window

`token-report.py --parallel --from <time> --to <time>`: each time is ISO 8601
(`2026-12-05T16:06:38Z`, or with an offset). With either flag, only records
whose timestamp is at or after `--from` and at or before `--to` count, for
the main transcript (cost, owner messages, owner active minutes, unblocked
asks) and for each `subagents/*.jsonl` transcript (teammate cost). A record
with no timestamp counts only when no flag is given. A session with no record
in the window gets no row. The `start` and `end` columns show the first and
last counted record. Without the flags the output is unchanged.

A run's window starts at the commit time of the goal branch's
`coordinator: start goal/<name>` commit and ends at the release pull
request's merge time (`gh pr view <n> --json mergedAt`). An unmerged or
abandoned run ends at the archive commit's time. `parallel-runs.md` "A run's
cost" gains: "Pass the run's window as `--from` and `--to`; the run's
`Session:` ids still pick the rows." Step 12 runs
`token-report.py --parallel --from <start> --to <merged>` and names the
window in its results line.

### Checks-first items

- **Marking.** At step 6, the coordinator marks each lane item that only
  writes checks (the plan's checks-first task, or its part in that lane) as
  `<item>: <title> (checks first)` in `LANES.md` Items, names the check
  files it adds, and names the item that makes them pass. The task added
  for it at step 7 has the same subject, ending `(checks first)`.
- **Lane.** For a `(checks first)` item, the lane worker commits when every
  `## Checks` command passes except failures in that item's own new check
  files, and says which ones fail in its `verified:` message.
- **Done gate.** `task_gate.py` runs and logs the checks as today, adds
  `"checks_first": true` to the log line, and exits 0 whatever the checks
  return when `task_subject` ends with `(checks first)` (case-sensitive,
  trailing spaces ignored). Every other subject keeps today's behaviour.
- **Merge.** After merging a `(checks first)` item, the coordinator runs
  every `## Checks` command. When the only failures are in that item's new
  check files, its Merges row reads
  `expected red: <check files> until <item>`, and other merges go on. Any
  other failure is red as today. The merge of the named item must be green
  for those files; if it is not, it is red as today.
- **RUN-LOG legend:** "Checks after: `green`, `expected red: <check files>
  until <item>` (a checks-first item), or `red: <command>`."

### Machine guards

- **Keep awake (step 3).** Where the agent has a keep-awake tool (the Claude
  desktop app's `request_keep_awake`), the coordinator requests it for the
  run and requests it again at each `/parallel continue`. Otherwise its step
  3 message says in one line that a machine that sleeps stalls the lanes.
- **Docker (steps 8, 10 and 11).** At step 6, when the repo's checks need
  Docker (a `## Checks` command or the repo's test setup runs `docker` or
  `docker compose`), the coordinator writes `Needs Docker: yes` on the line
  after the `## Checks` block. Before each of its own checks runs in a run so
  marked, it runs `docker info`. If that fails, it starts Docker the
  platform's way, waits up to 3 minutes for `docker info` to answer, and logs
  an Incidents row. If Docker still does not answer, it merges nothing more
  and asks the owner in the "Waiting on you" block.
- **Hold checks (steps 8, 10 and 11).** Before each of its own checks runs,
  the coordinator messages every running lane `hold checks` and waits for
  each `held` reply, up to 10 minutes; a lane that has not replied by then
  is named in an Incidents row and the run goes on. A lane told `hold
  checks` finishes the command it is running, replies `held`, and starts no
  check and marks no task completed until `resume`. The coordinator sends
  `resume` when its checks are done.

### ADR

ADR 0070 "Parallel runs measure only the run, merge checks-first items as
expected red, and guard the machine". It amends ADR 0065 (index: 0065's row
reads "accepted; amended by 0068, 0070") and narrows ADR 0007 as 0065 did:
the done gate exits 0 for a `(checks first)` task. If 0070 is taken on
`main` when this ships, use the next free number in the file, the index,
this spec's Scope and row 4's commands.

## Decisions

- **Checks-first items merge as expected red (chosen)** over holding the
  checks commit until the item that makes it pass (owner's pick,
  2026-12-08). The other lane sees the checks early and lanes keep their
  order; the cost is a third value in the checks column.
- **A time window, not more session ids.** The run's sessions are already
  known (ADR 0068); what overcounted was time after the release inside one
  of them. Start and end come from git and GitHub, so the window needs no
  new run-log field. (My call.)
- **The subject marks the item, not a new file.** The done gate already
  reads `task_subject`, and step 7 already creates one task per item, so the
  marker needs no new file and no lookup in `LANES.md`. (My call.)
- **The gate exits 0 for checks-first items but still logs.** The
  coordinator's merge-time check stays the gate (ADR 0065), and the log
  keeps the early warning. (My call.)
- **Only the coordinator's checks runs wait for idle lanes.** Holding lanes
  for each other would serialise the lanes; the load timeouts were in the
  coordinator's full run on the goal tip. (My call.)
- **Docker is checked only for runs that need it**, marked once at step 6,
  so repos without Docker pay nothing. (My call.)
- **No eval: the coordinator's question routing is unchanged.** The new
  behaviour is a filter (unit tests), a hook branch (hook tests) and command
  text (text tests); the existing `parallel-routing` eval still covers the
  "Waiting on you" block. Whether a live run applies the rules shows only in
  a real run (row 5). (My call.)
- **New test files instead of editing frozen ones.**
  `tests/test_task_gate.py`, `tests/test_task_gate_edges.py`,
  `tests/test_task_gate_goals.py`, `tests/test_parallel_templates.py` and
  `tests/test_parallel_many_goals.py` stay as they are and must still pass.
  (My call.)

## Success criteria

| # | Criterion | Check | Command | Pass | When |
|---|---|---|---|---|---|
| 1 | `token-report.py --parallel --from <t1> --to <t2>` on a fixture session with records before, inside and after the window (main and one `subagents/*.jsonl`) counts only the inside records in main cost, teammate cost, owner messages, owner active minutes and unblocked asks; an ask answered after `--to` is not counted; a session with no record in the window has no row; `start` and `end` show the first and last counted record; with no flags the output equals today's for the same fixture | test | `pytest tests/test_token_report_window.py` | exit 0 | before merge |
| 2 | With a live goal whose check fails: a task subject `a1: write the checks (checks first)` exits 0 and its log line has `"checks_first": true` and the check's exit code; the same subject with trailing spaces does too; `a2: build it` and `a1: (Checks First)` exit 2 as today; with a passing check both exit 0; with no live goal the hook exits 0 with no log | test | `pytest tests/test_task_gate_checks_first.py` | exit 0 | before merge |
| 3 | `parallel.md` step 6 marks `(checks first)` items with their check files and the item that makes them pass, and gives their tasks the same subject; step 8 writes `expected red: <check files> until <item>` and does not block other merges for it, and requires the named item's merge to be green; step 3 and `/parallel continue` request keep-awake where the agent has the tool, else say so in one line; steps 8, 10 and 11 run `docker info` before the coordinator's checks when `Needs Docker: yes`, wait up to 3 minutes and ask the owner if it still fails; steps 8, 10 and 11 send `hold checks`, wait up to 10 minutes for `held`, and send `resume`; step 12 passes `--from` and `--to`; `parallel-runs.md` "A run's cost" uses the window; the RUN-LOG legend has the three values and the file stays within 40 lines; `LANES.md` shows the `(checks first)` item format; `lane-worker.md` has the checks-first commit rule and the `hold checks` / `held` / `resume` messages | test | `pytest tests/test_parallel_run_measures.py` | exit 0 | before merge |
| 4 | The frozen parallel tests still pass unchanged; ADR 0070 and its index row exist and 0065's row says "amended by 0068, 0070"; row 7's follow-up is decided; this spec lints clean; the lite build is current; full suite and lint pass | test | `pytest tests/test_task_gate.py tests/test_task_gate_edges.py tests/test_task_gate_goals.py tests/test_parallel_templates.py tests/test_parallel_many_goals.py`, `ls knowledge/decisions/0070-parallel-run-measures.md`, `grep -c "amended by 0068, 0070" knowledge/decisions/README.md`, `grep -c "Status:\*\* decided" docs/superpowers/followups/2026-12-04-parallel-mode-7.md`, `python plugin/scripts/spec-lint.py docs/superpowers/specs/2026-12-08-parallel-run-measures-design.md`, `python scripts/build-lite.py --check`, `pytest`, `ruff check plugin tests scripts` and `ruff format --check plugin tests scripts` | all exit 0, each `grep` prints at least `1` | before merge |
| 5 | On the next real `/parallel` run after the merge, in a repo using the kit: every Merges row's Checks after is `green` or `expected red: ...`, with each expected red cleared by the named item's green merge; `token-report.py --parallel --from <start> --to <merged>` over the run's `Session:` ids shows 0 unblocked asks; no Incidents row names a sleep stall or a Docker outage that the run did not recover from by itself | measure | `python plugin/scripts/token-report.py --parallel --project <that repo> --from <start> --to <merged>` and that repo's archived `RUN-LOG.md` | all three hold | after merge: after 1 /parallel run |
