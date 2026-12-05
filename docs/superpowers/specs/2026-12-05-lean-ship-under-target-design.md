# Lean `/ship` gets under its cost targets: separate plan gating and a coordinating main session

- **Status:** approved
- **Date:** 2026-12-05
- **Frozen:** `plugin/evals/ship-plan-split/**`

## Purpose

The lean `/ship` orchestrator (ADR 0037) missed its success criterion, and
on 2026-12-05 the user decided to fix it forward: keep the lean design and
bring the cost down (follow-up entry
`docs/superpowers/followups/2026-10-20-lean-ship-orchestrator-1.md`,
backlog entry 9).

The miss has grown since it was recorded. `token-report.py --ship` lists 9
`/ship` runs from 2026-11-24 to 2026-12-04 (`8bf50616`, `c4b40e26`,
`dd0e9e1c`, `a2bbfe99`, `2a34c3a6`, `bc7747aa`, `d2178289`, `0de657db`,
`77566eff`; every run in that range, none excluded): median total 7.95M
cost-weighted tokens (main session 3.19M, subagents 4.21M) and median peak
main context 264k, with 5 of 9 runs above 250k. The old target, at
most 70% of a 4.5M baseline, was a flat number per run, so it partly
measured how big each feature was; the pre-lean transcripts behind that
baseline are gone, so it cannot be recomputed.

The user chose (2026-12-05) to measure cost **per plan task**. The 9 runs
divided by the `Task N` count of their plans give a median of **1.31M per
task** (range 0.96M to 2.28M). The target is a 30% cut: **0.92M per task**.

Where the tokens go, from the subagent `.meta.json` descriptions of those
runs:

- **Planning is half the subagent spend.** The one "write and gate the plan"
  subagent costs 1.2M to 4.6M per run by itself, because the plan gate's
  rounds and fixes run inside it and its context keeps growing; the gate's
  reviewer rounds under it add 0.6M to 2.3M (0.4M to 1.2M each, 2 to 3
  discovery rounds per run). The spec reaching `/ship` has already passed its
  own gate.
- **The two whole-branch reviews are not duplicates.** SDD's final review in
  step 4 is the run's only whole-branch bug hunt (ADR 0041), and step 6's
  `agent-kit:review` checks rules and spec, not bugs (ADR 0060). Together
  about 0.6M per run; both stay (the user's choice, 2026-12-05).
- **The main session is expensive by turn count, not by output.** Runs take
  230 to 310 assistant turns; context starts at 88k and sits near 190k at the
  median. In one run, about 50 of 123 Bash calls were the orchestrator
  reading code (`sed -n`, `grep -n`, `cat`) and 24 were test runs, work the
  lean design meant for subagents.

The user chose structural cuts with no model change (approach 1,
2026-12-05). Model and effort choices for subagents stay with harness-audit
item F3, so each saving can be attributed.

## Scope

**In:**

- `/ship` step 3: the plan writer and the plan gate run as two separate
  fresh subagents; the gate runs at most 2 discovery rounds and 1
  verification round under `/ship`.
- `agent-kit:plan-gate`: accepts round caps from its caller and records them.
- `/ship` steps 4, 5 and 8's CI loop, and `agent-kit:parallel-tasks`' after-
  wave suite under `/ship`: red suites and CI failures go to a fix subagent,
  and the main session does not read code to diagnose them.
- `token-report.py --ship`: `tasks` and `per task` columns.
- The criterion, its follow-up ledger entry, ADR 0067 amending ADRs 0020
  and 0037, a
  behaviour eval, the version bump and the `lite/` rebuild.

**Out:**

- Model or effort changes for any subagent (harness-audit F3).
- Trimming the 88k starting context (rules, command text, loaded skills).
- `/ship-fast`, `/ship-many` and `/parallel`, except where they share the
  files changed here (`/ship-many` children run `/ship` and inherit it).
- The plan gate outside `/ship`: run by hand, it keeps 3 discovery and 2
  verification rounds.
- The spec gate.
- The reviews: SDD's final whole-branch review, step 6's `agent-kit:review`
  and the delta check run as today.

Anti-goals: a cheaper run that ships worse code. Per-task reviews (spec and
quality), SDD's final whole-branch review, the step-6 review, the delta
check and every stop rule stay.

## Design

### §1 Plan writing and plan gating in separate subagents

Today step 3 dispatches one subagent that writes the plan, runs
`agent-kit:plan-gate` steps 1 to 6 and returns three lines. After this
change `/ship` dispatches two, one after the other, each **new**,
general-purpose, on the session's own model, with no conversation or summary:

1. **Writer.** Only when there is no existing plan. Its prompt is today's
   prompt up to and including the `## Your checks` sentence, ending with:
   "Do not run the plan gate, do not commit. Return exactly one line:
   `Plan: <repo-relative path>`." `/ship` checks that the file exists in the
   feature worktree and its `**Spec:**` line names the spec; on a failed
   check, the existing delete-restore-retry-once rule applies.
2. **Gate runner.** After the writer, or with an existing plan whose record
   check printed neither `ok:` nor `decisions not approved` (both of those
   keep today's routing: `ok:` goes to step 4, `decisions not approved` to
   (3a) or the stop rule, with no gate rerun). Its prompt names the worktree, spec, spec gate
   record and plan, and says: "Run the `agent-kit:plan-gate` skill on the
   plan, steps 1 to 6 only, with at most 2 discovery rounds and at most 1
   verification round. Do not run step 7, do not ask anything, do not commit.
   Return exactly three lines: `Plan: ...`, `Verdict: ...`, `Record: ...`"
   (as today, including `Record: none` at `P4-spec-gated`). `/ship` checks
   the result exactly as it checks today's single subagent, with the same
   retry rule.

Everything after the verdict (pass, fail, pass-with-decisions, irreversible
decisions, ADRs, ledger lines, commits) is unchanged.

`ship.md` is 19,798 bytes against the 20,000 limit in
`tests/test_skill_size.py`. Step 3's two dispatch prompts and their checks
move to a new reference file, `plugin/references/ship-plan.md`, which step 3
tells the main session to read and follow, the way the "Steps 8 to 12" line
points at `ship-finish.md`. `ship.md` must end up shorter than it is now.

### §2 Plan-gate round caps

`agent-kit:plan-gate` gains caller-set caps: when the caller states "at most
D discovery rounds and at most V verification rounds", step 4 uses D and V
in place of 3 and 2. With no caps stated, nothing changes. When the cap
stops discovery with `[blocking]` findings fixed in the last round, the
verification rounds run as today; when it stops with an unfixed `[blocking]`
finding, the verdict is `fail`, as when today's limit is reached. The gate
record gains one bullet below `Verdict`, `- **Round caps:** D discovery, V
verification (caller)`, only when caps were set; it is not part of any hash
(builder confirms against `spec-lint.py --verify-record`). The skill's
`description` line says rounds are "up to 3 ... unless the caller sets
lower caps".

### §3 The main session coordinates

The rule reaches the test and CI fix loops only: `/ship` step 4 (after each
task, and after each wave on the `agent-kit:parallel-tasks` path, whose
step 3 "After the wave" gets the same fix subagent when the caller is
`/ship`), step 5, and step 8's CI loop, which repeats step 5. Fixing stays in
the main session, as today, in step 3 (a second failed check), on a
frozen-check exit 2, and for the step-6 and step-8b review fixes. In the
steps it reaches, the "debugged ... in the main session" wording goes:

- **Step 4.** After each task, the main session runs the full suite and lint
  from `CLAUDE.md` keeping only each command's last lines (pass/fail summary)
  and confirms the task's commit, as today. On red, it does not read source
  or test files and does not use `systematic-debugging` itself: it dispatches
  a **new** general-purpose fix subagent with the worktree path, the failing
  command, its summary output, the task text from the plan and the Frozen
  constraint, which uses `superpowers:systematic-debugging`, fixes, runs the
  suite and lint, commits and returns one line (`Fixed: <sha>` or
  `Blocked: <reason>`). `Blocked` on a decision the spec does not settle is a
  stop rule; any other `Blocked` gets one more fix subagent, and only after a
  second non-decision `Blocked` does the main session debug with
  `systematic-debugging` (the one named exception).
- **Step 5.** On a red CI run, the main session saves `gh run view <id>
  --log-failed` to a scratchpad file and dispatches the same fix subagent
  with that file's path instead of the summary; the attempt counting is
  unchanged.
- **Rule text** (once, at the start of step 4, and pointed to from steps 5
  and 8): in these fix loops the main session reads plans, specs, gate
  records, ledger and subagent reports; it does not read source or test
  files to work out a problem. Reading a file to check a result
  (`git log`, the plan's `**Spec:**` line, a record's `Verdict`) is fine.

### §4 Measuring per plan task

`token-report.py --ship` adds two columns after `total`: `tasks` and
`per task`. A run's plan is the last `docs/superpowers/plans/*.md` path its
main transcript names whose file, read from the project's default branch
(`git show <ref>:<path>`), has a `**Spec:**` line; `tasks` is that file's
count of headings matching `^#{2,3} Task \d+`. With no plan found, both
cells are `-` and the run is left out of the `per task` median. The median
row gains the median of `per task`. The `--parallel` report and the other
modes are unchanged.

### §5 Criterion, ledger and records

- Row 9 below is the new cost criterion; its follow-up ledger entry is
  written by `/ship` as usual. The old entry
  (`2026-10-20-lean-ship-orchestrator-1.md`, decided) gets one Evidence line
  pointing at this spec and the new entry; it is not reopened.
- ADR 0067 "Lean `/ship` measured per plan task, with split plan gating and
  a coordinating main session" amends two ADRs: 0037 (the per-task target
  and its baseline, and §1 to §3 as the new shape of the lean run) and 0020
  (the plan gate's 3 + 2 round limits become caller-cappable, 2 + 1 under
  `/ship`). Each of those gains
  an "Amended by ADR 0067" line below its Status; the decisions README gets
  the row.
- Backlog entry 9 is marked in progress, then shipped by the PR.
- Version 2.3.0; `python scripts/build-lite.py` rerun and `lite/`
  committed. `ship-plan.md` is shipped in `lite/` with the same full-only
  and lite-only blocks as the step-3 text it replaces.

### §6 Eval

`plugin/evals/ship-plan-split/` is a behaviour eval in the format of
`plugin/evals/plan-gate-checks-first/` (`allowed_tools: [Read, Glob, Grep]`,
graders of `type: regex` on `target: last_message`, 3 runs), because `claude
plugin eval` graders read only the last message or files, not tool calls. It
is a dry run: the scaffold holds a small repo (`src/`, `tests/`, `CLAUDE.md`),
a gated spec with its record, no plan, a copy of the plugin's `ship.md` and
`references/ship-plan.md`, and a file `red-suite.txt` with a failing pytest
summary. The prompt tells the model it is the `/ship` main session at step 3
with no existing plan, then at step 4 with `red-suite.txt` as the suite
output after Task 1, and asks it to read the command and reference files and
list, in order, each subagent it would dispatch (with its prompt's key
sentences) and each file it would open itself, without dispatching or
running anything. Two cases:

- **`plan-split`** passes when the answer lists a writer whose prompt says
  not to run the plan gate, then a separate gate runner whose prompt has "at
  most 2 discovery rounds and at most 1 verification round".
- **`red-suite`** passes when the answer lists a fix subagent for the red
  suite and does not list any file under the scaffold's `src/` or `tests/`
  as one the main session opens.

## Decisions

- **Measure per plan task.** The user's choice (2026-12-05): a flat number
  per run partly measures the size of the feature. Rejected: keeping 3.15M
  per run. Known effect: planning and review cost roughly the same at any
  plan size, so small plans read as expensive and more tasks read cheaper;
  the reader of the follow-up weighs that.
- **New baseline 1.31M per task, target 0.92M; peak under 250k on every
  run.** The user's choice (2026-12-05). Rejected: converting the 4.5M
  baseline (its transcripts are gone).
- **Structural cuts, Opus everywhere.** The user's choice (2026-12-05).
  Rejected: adding cheaper models (merges F3 into this change, no
  attribution) and models only (leaves peak context as it is).
- **Plan gate capped at 2 discovery + 1 verification under `/ship`.** The
  user's choice (2026-12-05). Rejected: 1 + 1 (larger saving, more risk) and
  no cap (the target then rests on §3 alone).
- **Both whole-branch reviews stay.** The user's choice (2026-12-05): SDD's
  final review is the only whole-branch bug hunt, and dropping it would trade
  quality for about 0.3M per run. Rejected: skipping SDD's review with
  `agent-kit:review` as the only final review, and a combined review with a
  third, bug-hunting `agent-kit:review` reviewer (small saving, changes every
  caller of `agent-kit:review`). The target rests on §1 to §3: roughly
  −1.5M on planning and −0.9M in the main session, about −32%.
- **A fix subagent, not main-session debugging, in the test and CI loops
  only.** My call: debugging is where the main session reads code and grows;
  one fresh context per failure costs less than carrying it to the end of
  the run. Steps 3, 6, 8b and frozen-check exit 2 keep main-session fixing,
  because those fixes need the review or gate findings the main session
  holds, and a second non-decision `Blocked` falls back to it rather than
  stopping the run.
- **Existing test files are edited, so not frozen.** My call: rows 1 to 4,
  7 and 8 run test files this change extends (`test_ship_command.py`,
  `test_skill_size.py`, `test_plan_gate_skill.py`, `test_spec_lint.py`,
  `test_token_report.py`, `test_lite_build.py`,
  `test_parallel_tasks_skill.py`); only the new eval
  is frozen.
- **The eval is a dry run graded on the last message.** My call: `claude
  plugin eval` cannot grade tool calls, and a real `/ship` run to step 3
  needs a remote, a gate record and billed subagents.
- **Step 3's prompts move to `references/ship-plan.md`.** My call: `ship.md`
  is 202 bytes under its size limit.

## Success criteria

| # | Criterion | Check | Command | Pass | When |
|---|---|---|---|---|---|
| 1 | `ship.md` step 3 points at `references/ship-plan.md`; that file holds a writer prompt that says not to run the plan gate and returns one `Plan:` line, and a gate-runner prompt that runs plan-gate steps 1 to 6 with at most 2 discovery and 1 verification rounds and returns the three lines; `ship.md` is shorter than 19,798 bytes and every skill stays under its size limit | test | `pytest tests/test_ship_command.py tests/test_skill_size.py` | exit 0 | before merge |
| 2 | Plan-gate reads caller caps for discovery and verification rounds, keeps 3 and 2 without them, records `Round caps:` only when set, and `--verify-record` accepts a record with that bullet | test | `pytest tests/test_plan_gate_skill.py tests/test_spec_lint.py` | exit 0 | before merge |
| 3 | Steps 4 and 5 send a red suite or red CI run to a fix subagent returning `Fixed:` or `Blocked:`, step 4 says the main session does not read source or test files to work out a problem in these loops, and `parallel-tasks`' after-wave red suite goes to the fix subagent when the caller is `/ship` | test | `pytest tests/test_ship_command.py tests/test_parallel_tasks_skill.py` | exit 0 | before merge |
| 4 | `token-report.py --ship` prints `tasks` and `per task` columns, counts `Task N` headings of the run's plan read from the default branch, prints `-` and leaves the run out of the median with no plan, and its median row has the per-task median | test | `pytest tests/test_token_report.py` | exit 0 | before merge |
| 5 | In the dry run, `/ship` lists a writer that does not run the plan gate, then a separate gate runner capped at 2 discovery and 1 verification rounds; on a red suite it lists a fix subagent and opens no file under `src/` or `tests/` itself | eval | `claude plugin eval plugin --case "ship-plan-split*" --no-publish --trust-plugin --scaffold --ablation none` | all runs pass (threshold 1.0) | before merge |
| 6 | ADR 0067 and its README row exist; ADRs 0037 and 0020 name 0067; the old follow-up entry has an Evidence line naming this spec; this spec and its plan lint clean; ledger entries pass `--check` | test | `ls knowledge/decisions/0067-*.md`, `grep -c 0067 knowledge/decisions/README.md knowledge/decisions/0037-lean-ship-orchestrator.md knowledge/decisions/0020-gates-end-with-verification.md`, `grep -c 2026-12-05-lean-ship-under-target docs/superpowers/followups/2026-10-20-lean-ship-orchestrator-1.md`, `python plugin/scripts/spec-lint.py docs/superpowers/specs/2026-12-05-lean-ship-under-target-design.md`, `python plugin/scripts/followups.py --check` | ls exits 0; each grep prints 1 or more; lint and `--check` exit 0 | before merge |
| 7 | `lite/` has `references/ship-plan.md` and the build is current; the version is 2.3.0 | test | `python scripts/build-lite.py --check`, `pytest tests/test_lite_build.py`, `grep -c '"version": "2.3.0"' plugin/.claude-plugin/plugin.json` | both exit 0; grep prints 1 | before merge |
| 8 | Full suite and lint pass | test | `pytest`, `ruff check plugin tests scripts`, `ruff format --check plugin tests scripts` | all exit 0 | before merge |
| 9 | Over the next 3 real `/ship` runs, the median cost per plan task is at most 0.92M and every run's peak main context is under 250k | measure | `python plugin/scripts/token-report.py --ship --project <repo-root>` | the median of the `per task` cells of the three rows dated after the merge, computed by hand from the report, ≤ 0.92M; every `peak ctx` < 250,000 | after merge: after 3 /ship runs |
| 10 | Quality holds over the same 3 runs: no PR merged to `main` within 7 days of a run fixes a defect in lines that run's PR added | manual | For each PR merged to `main` within 7 days of each run, `git blame` the lines its diff removes or changes on the commit before it, and check whether any come from that run's squash commit | no such PR; any hit is recorded as Evidence on the ledger entry | after merge: after 3 /ship runs |
