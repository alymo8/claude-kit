# Parallel runs measure only the run, merge checks-first items as expected red, and guard the machine

- **Status:** approved
- **Date:** 2026-12-08
- **Frozen:** `tests/test_token_report_window.py`, `tests/test_task_gate_checks_first.py`, `tests/test_parallel_run_measures.py`, `tests/test_task_gate.py`, `tests/test_task_gate_edges.py`, `tests/test_task_gate_goals.py`, `tests/test_parallel_templates.py`, `tests/test_parallel_many_goals.py`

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
- `plugin/commands/parallel.md`: steps 3, 6, 7, 8, 10, 11 and 12, as below.
- `plugin/references/parallel-runs.md`: "A run's cost" uses the run's window.
- `plugin/templates/coordination/RUN-LOG.md`: the Checks after legend gains
  `expected red`.
- `plugin/templates/coordination/LANES.md`: the item format can mark an item
  `(checks first)` with its check-file lines, an empty `## Expected red`
  section, and the expected-red exception in "Definition of done".
- `plugin/templates/agents/lane-worker.md`: step 1 reads `## Expected red`;
  steps 5 and 6 take the expected-red exception; the "hold checks" and
  "resume" messages.
- `knowledge/decisions/0070-parallel-run-measures.md` (new) and its row in
  `knowledge/decisions/README.md`; ADR 0065's and ADR 0007's rows and the
  Status lines of `knowledge/decisions/0065-parallel-mode.md` (today
  `accepted`, it becomes `accepted; amended by 0068, 0070`) and
  `knowledge/decisions/0007-hooks-are-python-exit-zero.md` (it becomes
  `accepted; amended by 0065, 0070`).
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
request's merge time. Both come from the release pull request, which keeps
the branch's commits after step 11's clean-up deletes `goal/<name>`:
`gh pr view <n> --json commits,mergedAt`, `<start>` being the
`committedDate` of the commit whose `messageHeadline` is
`coordinator: start goal/<name>`, and `<merged>` being `mergedAt`. A run
with no merged release pull request (unmerged or abandoned) ends at the
time of the last commit on its goal branch. `parallel-runs.md` "A run's
cost" gains: "Pass the run's window as `--from` and `--to`; the run's
`Session:` ids still pick the rows." Step 12 runs
`token-report.py --parallel --from <start> --to <merged>` and names the
window in its results line.

### Checks-first items

- **Marking (step 6).** The coordinator marks each lane item that only
  writes checks (the plan's checks-first task, or its part in that lane) as
  `<item>: <title> (checks first)` in `LANES.md` Items. Under it, one line
  per check file it adds: `<check file> until <item>[, <item>...]`, naming
  every item, in any lane, that must merge before that file passes.
- **Task subject (step 7).** The task added for a checks-first item has the
  same subject, ending `(checks first)`.
- **Outstanding expected red (step 8).** `LANES.md` gains a
  `## Expected red` section, empty in the template (its heading only). When
  a checks-first item merges, the coordinator copies its
  `- <check file> until <item>[, <item>...]` lines there and commits. A
  file's line is removed, and committed, at the first merge after which
  every item it names has merged and that file passes. Lines under the
  heading that start with `- `, up to the next `## `, are its entries.
- **Merge (step 8).** After each merge the coordinator runs every
  `## Checks` command. When every failure is in a file listed under
  `## Expected red`, the Merges row reads `expected red: <check file>, ...`
  (the failing files) and other merges go on, and the other lanes are told
  to sync as after a green merge. Any other failure is red as today. Once
  every item a line names has merged, a failure in that file is red as
  today: it goes back to the lane of the last named item, the coordinator
  appends ` (due)` to that file's line, and the line is removed when the
  file passes. A failure in a file whose line was removed
  is red as today.
- **Release (step 11).** The release starts only with `## Expected red`
  empty; a remaining entry is red and goes back to the lane of its last
  named item.
- **Lanes.** `lane-worker.md` step 1 also reads `LANES.md`'s
  `## Expected red` section; steps 5 and 6 let the lane commit an item and
  mark its task completed when every `## Checks` failure is in that item's
  own new check files (a checks-first item) or in a file listed under
  `## Expected red` whose line is not marked ` (due)`, and the `verified:`
  message names those files.
  `LANES.md`'s "Definition of done" gains the same exception.
- **Done gate.** `task_gate.py` runs and logs the checks as today. It exits
  0 whatever the checks return, adding `"checks_first": true` to the log
  line, when `task_subject` ends with `(checks first)` (case-sensitive,
  trailing spaces ignored); and it exits 0 whatever the checks return,
  adding `"expected_red": true`, when the goal's `LANES.md` has at least one
  `## Expected red` entry. The coordinator's merge-time check stays the gate
  (ADR 0065), and the hook stays an early warning. `passed` still records
  whether the checks passed. Both exceptions apply only to check results:
  a missing lane worktree or an unclaimed teammate exits 2 as today.
- **RUN-LOG legend:** "Checks after: `green`, `expected red: <check
  files>` (each listed under `## Expected red`), or `red: <command>`."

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
- **Hold checks (steps 8 and 10).** Before each of its own checks runs,
  the coordinator messages every running lane `hold checks` and waits for
  each `held` reply, up to 10 minutes; a lane that has not replied by then
  is named in an Incidents row and the run goes on. A lane told `hold
  checks` finishes the command it is running, replies `held`, and starts no
  check and marks no task completed until `resume`. The coordinator sends
  `resume` when its checks are done.

### ADR

ADR 0070 "Parallel runs measure only the run, merge checks-first items as
expected red, and guard the machine". It amends ADR 0065 (index: 0065's row
reads "accepted; amended by 0068, 0070") and amends ADR 0007 (0007's row
reads "accepted; amended by 0065, 0070"): the done gate exits 0 in two more
cases, a `(checks first)` task and a goal with an outstanding expected red.
Both ADR files' Status lines say the same. If 0070 is taken on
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
- **The gate exits 0 for checks-first items, and for every task while an
  expected red is outstanding, but still logs.** The coordinator's
  merge-time check stays the gate (ADR 0065), and the log keeps the early
  warning. Matching each failure to the listed files inside the hook would
  mean parsing every test runner's output; the coordinator reads the output
  at merge time instead. Without this, every lane that synced the checks
  would stall until the checks passed, which undoes the chosen option.
  (My call.)
- **Outstanding expected reds live in `LANES.md`, one line per check
  file.** Lanes and the hook already read it, and only the coordinator edits
  it. A check file often needs several later items, in either lane, before
  it passes, so each line lists every one and clears only when all have
  merged and the file passes. (My call.)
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
| 2 | With a live goal whose check fails: a task subject `a1: write the checks (checks first)` exits 0 and its log line has `"checks_first": true` and the check's exit code; the same subject with trailing spaces does too; `a2: build it` and `a1: (Checks First)` exit 2 as today; with a passing check both exit 0; with a `- ` entry under `## Expected red` in the goal's `LANES.md`, `a2: build it` with a failing check exits 0 and logs `"expected_red": true` and `"passed": false`, and with that section holding only its heading it exits 2; with that entry present, a teammate with no lane worktree still exits 2; with no live goal the hook exits 0 with no log | test | `pytest tests/test_task_gate_checks_first.py` | exit 0 | before merge |
| 3 | `parallel.md` step 6 marks `(checks first)` items with one `<check file> until <item>[, <item>...]` line per check file; step 7 gives their tasks the same subject; step 8 copies those lines under `## Expected red` when the item merges, removes a file's line once every item it names has merged and the file passes, writes `expected red: <check files>` when every failure is in a listed file without blocking other merges, tells the other lanes to sync after an expected red merge, and treats any other failure, a failure in a file whose named items have all merged, or a failure in a removed file, as red; step 11 starts the release only with `## Expected red` empty; `lane-worker.md` step 1 reads `## Expected red` and steps 5 and 6 allow a commit and task completion when every failure is in the item's own check files or a listed file not marked ` (due)`; step 8 marks a line ` (due)` when it sends its failure back; `LANES.md` "Definition of done" has the same exception; step 3 and `/parallel continue` request keep-awake where the agent has the tool, else say so in one line; steps 8, 10 and 11 run `docker info` before the coordinator's checks when `Needs Docker: yes`, wait up to 3 minutes and ask the owner if it still fails; steps 8 and 10 send `hold checks`, wait up to 10 minutes for `held`, and send `resume`; step 12 passes `--from` and `--to`, taken from `gh pr view <n> --json commits,mergedAt`; `parallel-runs.md` "A run's cost" uses the window and names that source; the RUN-LOG legend has `green`, `expected red: <check files>` and `red: <command>` and the file stays within 40 lines; `LANES.md` shows the `(checks first)` item format and an empty `## Expected red` section and stays within 80 lines; `lane-worker.md` has the checks-first commit rule and the `hold checks` / `held` / `resume` messages | test | `pytest tests/test_parallel_run_measures.py` | exit 0 | before merge |
| 4 | The frozen parallel tests still pass unchanged; ADR 0070 and its index row exist, 0065's row and file say "amended by 0068, 0070" and 0007's say "amended by 0065, 0070"; row 7's follow-up records the 2026-12-08 fix-forward decision; row 4's follow-up stays open with its re-arm; this spec lints clean; the lite build is current; full suite and lint pass | test | `pytest tests/test_task_gate.py tests/test_task_gate_edges.py tests/test_task_gate_goals.py tests/test_parallel_templates.py tests/test_parallel_many_goals.py`, `ls knowledge/decisions/0070-parallel-run-measures.md`, `grep -c "amended by 0068, 0070" knowledge/decisions/README.md`, `grep -c "amended by 0065, 0070" knowledge/decisions/README.md`, `grep -c "amended by 0068, 0070" knowledge/decisions/0065-parallel-mode.md`, `grep -c "amended by 0065, 0070" knowledge/decisions/0007-hooks-are-python-exit-zero.md`, `grep -c "2026-12-08: fix forward" docs/superpowers/followups/2026-12-04-parallel-mode-7.md`, `grep -c "Re-armed at:" docs/superpowers/followups/2026-12-05-parallel-many-goals-4.md`, `python plugin/scripts/spec-lint.py docs/superpowers/specs/2026-12-08-parallel-run-measures-design.md`, `python scripts/build-lite.py --check`, `pytest`, `ruff check plugin tests scripts` and `ruff format --check plugin tests scripts` | all exit 0, each `grep` prints at least `1` | before merge |
| 5 | On the next real `/parallel` run after the merge, in a repo using the kit: every Merges row's Checks after is `green` or `expected red: ...`, and `## Expected red` is empty at the release; `token-report.py --parallel --from <start> --to <merged>` over the run's `Session:` ids shows 0 unblocked asks; no Incidents row names a sleep stall or a Docker outage that the run did not recover from by itself | measure | `gh pr view <release PR> --json commits,mergedAt` for `<start>` and `<merged>`, then `python plugin/scripts/token-report.py --parallel --project <that repo> --from <start> --to <merged>`, and that repo's archived `RUN-LOG.md` | all three hold | after merge: after 1 /parallel run |
