# Success criteria become a table of executable checks, written first, with behaviour evals for prompt changes

- **Status:** approved
- **Date:** 2026-12-03
- **Frozen:** `plugin/evals/plan-gate-checks-first/**`

## Purpose

Addy Osmani's essay "Your Ambition is your Agent's Bottleneck" (2026) argues
that once building is cheap, the limit is validation: checking that the work
is right, deciding whether it ships, and dropping what does not pay off. A
team can only take on bigger work as fast as its checks keep up.

The kit already asks for checks, but loosely:

- `spec-lint.py` rule `L7-criterion` passes a criterion that contains any
  backticked span or a word such as "check" or "verify".
- The `- **Frozen:**` bullet exists, but 4 of the 40 earlier specs under
  `docs/superpowers/specs/` use it.
- For prompt work (skills, commands, hooks), the tests assert that the
  prompt *text* holds certain strings (for example that
  `references/ship-finish.md` contains `Done: merged #`). Nothing runs the agent and checks what it *does*
  before merge, so many features end with "first live run pending" and are
  only judged weeks later, if at all.

This change makes every success criterion a row in a table with a check type,
a command and a pass threshold; has the plan write those checks first and
show them failing; freezes them; and, for specs that change a skill, command
or hook, requires at least one behaviour eval of the feature's core
behaviour, run with Claude Code's built-in `claude plugin eval` before the
push. The user chose core-behaviour-only evals (not every criterion, not a
schedule) and the built-in tool over a kit-built runner (2026-12-03).

## Scope

**In:**

- `plugin/scripts/spec-lint.py`: the criteria table rule `L7-table` and the
  eval-row rule `L10-eval-row`, for specs dated 2026-12-04 or later; `L7-criterion`
  keeps applying to older specs (Design, Lint rules).
- `plugin/references/spec-lint-checks.md`: the same two rules, written for
  agent-kit-lite (Design, Lite).
- `plugin/skills/spec-gate/rubric.md`: check 5 "Checkability" and check 9
  "Frozen evaluator" updated (Design, Gates).
- `plugin/skills/plan-gate/rubric.md`: check 5 "Verification" gains the
  checks-first rule, and checks 1 "Coverage map", 5 and 8 "Your checks"
  exempt `after merge` rows (Design, Gates).
- `plugin/references/pr-body.md`: an **After-merge checks** section in the
  `/ship` PR body (Design, The criteria table).
- `plugin/commands/ship.md`: run the spec's `eval` rows before each push,
  and one Stop rules bullet (Design, /ship).
- `plugin/references/eval-rows.md` (new): how `/ship` runs `eval` rows, so
  `ship.md` stays under its 20,000-character limit (Design, /ship).
- `.gitignore`: ignore the eval results folder under `plugin/` (Design, /ship).
- `plugin/conventions/spec-driven-development.md`: the criteria table, the
  check types, checks-first and behaviour evals (Design, Convention).
- `plugin/evals/plan-gate-checks-first/` (new): the kit's first eval case,
  and this spec's own core-behaviour check (Design, First eval case).
- Tests: `tests/test_spec_lint.py`, `tests/test_spec_gate_skill.py`, `tests/test_plan_gate_skill.py`,
  `tests/test_ship_command.py`, and
  `tests/test_lite_build.py` updated for the above (the lite build already
  copies from an allowlist, so a guard test asserts `lite/` has no evals directory;
  `plugin/references/eval-rows.md` does ship in `lite/` because `ship.md`
  names it).
- `knowledge/decisions/0062-executable-criteria-and-behaviour-evals.md` (new)
  and its row in `knowledge/decisions/README.md`.
- Version bump to 1.6.0 in `plugin/.claude-plugin/plugin.json` and a
  rebuilt `lite/`.

**Out:**

- The after-merge ledger, triggers firing, evidence collection and the
  keep / fix forward / simplify decision: spec #1 (the follow-up ledger).
  This spec only defines the `after merge` value and requires a trigger.
- Variants built from brainstorming: spec #4.
- `/ship-fast` and its spec template `plugin/references/ship-fast-spec.md`:
  it is ungated by design (ADR 0021); its specs keep the list format.
- Re-linting or converting the 40 existing specs.
- Eval runners other than `claude plugin eval`: other agents (Vibe, Codex)
  run the same command through the shell and need the `claude` CLI.
- Evals for agent-kit-lite: `plugin/evals/` is not shipped in `lite/`.
- Scheduled or nightly eval runs.

## Design

### The criteria table

`## Success criteria` holds one Markdown table (prose may come before or
after it) with these columns, in this order:

| # | Criterion | Check | Command | Pass | When |
|---|---|---|---|---|---|

- **#**: 1, 2, 3 in order. Plans and reviews cite criteria by this number.
- **Criterion**: the outcome, in plain words.
- **Check**: one of `test`, `eval`, `measure`, `ui`, `judge`, `manual`.
  - `test`: a unit or integration test.
  - `eval`: a `claude plugin eval` case (behaviour of a skill, command or
    hook).
  - `measure`: a number from a command, compared to a threshold.
  - `ui`: a browser test (for example Playwright), a screenshot comparison,
    accessibility or performance budget.
  - `judge`: an LLM grading against a written rubric file named in Command.
  - `manual`: a check only a person can do. A `manual` row with When
    `before merge` becomes a bullet under the plan's `## Your checks`.
- **Command**: a backticked command for every type except `manual`, whose
  cell says what to open or do.
- **Pass**: the threshold: an exit code, an expected output, a number with a
  comparison, or for `eval` always "all runs pass (threshold 1.0)": `L7-table`
  rejects any other Pass value on an `eval` row, and `/ship` stops with
  `Stopped: eval rows could not run (threshold below 1.0 or fewer than 3 runs)` when a row's
  Command sets `--threshold` below 1.0 or `--runs` below 3.
- **When**: `before merge` or `after merge`. An `after merge` row also names
  its trigger in the same cell: `after merge: after 3 /ship runs` or
  `after merge: on 2027-01-15`.

Until the follow-up ledger (spec #1) exists, `after merge` rows of any type
are not checked by the plan: plan-gate checks 1 "Coverage map", 5
"Verification" and 8 "Your checks" exempt them, so no task has to check them
and they never become `## Your checks` bullets, and
`/ship` lists them in the PR body under an **After-merge checks** heading
(row number, criterion, trigger).

### Lint rules

For specs whose `- **Date:**` is 2026-12-04 or later (the day after this
spec, so this spec and older ones keep the list format; this spec's own
criteria use the table anyway):

- `L7-table`: `## Success criteria` has exactly one table with the six
  column headers above; every row has a non-empty cell in each column; `#`
  counts from 1 with no gaps; Check is one of the six types; Command holds a
  backticked span unless Check is `manual`; When starts with `before merge`
  or `after merge`, and `after merge` is followed by `:` and a trigger; an
  `eval` row's Pass is `all runs pass (threshold 1.0)`.
- `L10-eval-row`: when a backticked path in Scope's In list matches
  `skills/**/SKILL.md`, `skills/**/*.md`, `commands/*.md` or `hooks/**`
  and lies inside a plugin root (a directory holding
  `.claude-plugin/plugin.json`; paths such as `.claude/skills/` in a repo
  that is not a plugin do not trigger it), the table has at least one `eval` row with When
  `before merge`, or `## Decisions` has an entry starting `No eval:`
  followed by the reason.

Older specs keep `L7-criterion`. `plugin/references/spec-lint-checks.md`
carries both new rules for agent-kit-lite.

### Gates

- Spec-gate check 5, "Checkability": a row whose command would not show the
  criterion is met (it checks text the change writes instead of the
  behaviour the criterion names, or its threshold is vague) is `blocking`,
  class `uncheckable`.
- Spec-gate check 9, "Frozen evaluator": the eval cases a `before merge`
  row runs (the case directories under `<plugin root>/evals/` that its
  `--case` glob matches, or every case there when it has none) and every
  test file its Command names must appear in the
  `- **Frozen:**` bullet, or `## Decisions` says why it is not frozen.
  Missing for an `eval` row is `blocking`, class `wrong-build` (an
  unfrozen evaluator can be edited until it passes); for other rows it stays
  `minor`.
- Plan-gate check 5, "Verification": Task 1 creates every check the spec's
  `before merge` rows name that does not exist yet (tests, eval cases,
  rubric files), runs them, and states that they fail (or, for a check of
  behaviour that already partly exists, which assertions fail). Later tasks
  make them pass. A plan without this is `blocking`. Docs-only and
  config-only specs are exempt, as today.

### /ship

Before every push `/ship` makes (step 5's first push, every CI-fix push,
the pushes after the review and late-fix commits of steps 6 and 8, step 7's
capture-learnings push, and step 9's `--force-with-lease` push after the
rebase, which may bring in other plugin changes), `/ship` runs every
`eval` row with When `before merge`, from the feature worktree, following
`plugin/references/eval-rows.md`. A row is skipped for a push only when the
ledger has an `Eval-passed: <row #> <sha>` line and either `<sha>` is the
current `HEAD`, or `git diff --name-only <sha> HEAD` lists no path under
the row's plugin root. A resumed run applies the same rule, so an
`Eval-passed:` line for an older SHA counts only when nothing under that
plugin root changed since. A row's plugin root is the directory its Command
targets (the path after `claude plugin eval`, `plugin` in row 3), which
must hold `.claude-plugin/plugin.json`; other plugin roots in the repository
(here `lite/`) do not count. For `L10-eval-row`, any directory holding a
manifest counts.

- The command is the row's Command. `/ship` always adds `--no-publish`,
  `--trust-plugin` and `--ablation none` (the score is the plugin's own; no
  baseline arm), adds `--scaffold` because the cases are the repo's own,
  gated and frozen, and adds `--output-dir <dir>` and
  `--report <dir>/report.html` with `<dir>` a new directory outside the
  repository (the session's scratchpad, else the system temp directory), so
  results and transcripts never land in the worktree. It adds
  `--max-cost-usd <n>` only when the environment variable
  `CLAUDE_KIT_EVAL_MAX_USD` is set.
- `.gitignore` ignores `plugin/evals/results/`, the tool's default output
  folder, for eval runs made by hand.
- Exit 0: write `Eval-passed: <row #> <HEAD_SHA>` to the ledger and push.
- Exit 1 (a case below threshold): `superpowers:systematic-debugging`, fix
  (never in a frozen file), commit, re-run. Eval fix attempts have their own
  counter, separate from the CI counter: after 3 attempts on this branch
  with the row still below threshold, stop with
  `Stopped: eval rows below threshold after 3 fix attempts`.
- Exit 2 (cost ceiling hit), any other non-zero exit (a malformed case, a
  failed scaffold, a `--case` glob that matches nothing), or the command
  missing (`claude plugin eval --help` fails): stop with
  `Stopped: eval rows could not run (<reason>)`.
- `/ship` never merges with an `eval` row unrun or failing at the current
  plugin code: when it cannot run one it stops. It runs the command through the
  shell whatever agent runs `/ship` (Vibe and Codex included), so all it
  needs is the `claude` CLI on `PATH`; a missing CLI is the "command
  missing" case above and stops the run. An `eval` row whose Command targets
  no directory holding `.claude-plugin/plugin.json` cannot run either: `/ship` stops with
  `Stopped: eval rows could not run (no plugin root)`.
- `ship.md` gets one sentence in step 5 that points at the reference file,
  and one Stop rules bullet: "Eval rows could not run, or stay below
  threshold after 3 fix attempts (see `references/eval-rows.md`)." ("These
  are the only reasons to stop" stays true.) If both do not fit in the characters left under the 20,000 limit,
  the plan shortens existing `ship.md` wording without changing behaviour;
  `tests/test_skill_size.py` keeps it under the limit.

`/ship-many` children run `/ship`, so they inherit this.

### Convention

`plugin/conventions/spec-driven-development.md`:

- "Spec anatomy": Success criteria are the table above, with its header
  `| # | Criterion | Check | Command | Pass | When |`.
- A new section, "Executable checks", covering the six types, checks-first,
  Frozen by default for `before merge` checks, and when to use `eval`.
- A new section, "Behaviour evals": cases live in `<plugin root>/evals/<case>/`
  (`prompt.md` or `case.yaml`, plus `graders/`); 3 runs per case and every
  run must pass (the tool's defaults); an eval that passes only sometimes is
  a failure to fix in the prompt or the eval; anything touching GitHub runs
  against a local bare repository with `gh` replaced by a stub on `PATH`;
  always `--no-publish`; evals cover a command's steps in parts, never a
  full end-to-end `/ship`.

### First eval case

`plugin/evals/plan-gate-checks-first/` proves the wiring end to end and is
this spec's core-behaviour check. Its scaffold copies a fixture repository
holding a gated spec in the new table format and a plan whose Task 1 does
not write the checks. In that plan every task, Task 1 included, writes and
runs its own failing test, so today's check 5 ("each task writes a failing
test") finds no gap; the only defect is that Task 1 does not create the
checks the spec's `before merge` rows name. The prompt has the agent run the plan gate's reviewer
step on that plan with `plugin/skills/plan-gate/rubric.md`; a deterministic
grader passes when the review has a `[blocking]` finding under check 5 that
names Task 1. A second fixture plan, whose Task 1 does write and run the
checks, must get no such finding (a second case or a second grader in the
same suite); both live under `plugin/evals/plan-gate-checks-first/` so the
Frozen glob covers them. The plan settles the file formats from the `claude plugin eval`
documentation, and whether the case runs the whole skill or only its
reviewer step, within `max_turns` of 30. The build plan's Task 1 runs the
case against the unchanged rubric and shows the flagged-plan case failing,
so the eval proves the new rule and not the old one.

## Decisions

- **Built-in `claude plugin eval`, not a kit runner.** It already runs cases
  3 times, scores against a threshold (default 1.0), sandboxes the agent,
  stubs MCP servers, bounds turns and time, and can cap cost. Rejected: a
  Python runner around headless `claude -p`, which would rebuild the
  sandbox, graders and reports, and could later drive other agents. The cost
  accepted: behaviour evals need the `claude` CLI installed, whatever agent
  runs `/ship`, and cover only plugins,
  and the case format may change between Claude Code versions (the tests
  catch that when the first case stops running).
- **Evals for core behaviour only.** At least one `eval` row per spec that
  changes a skill, command or hook; other criteria use cheaper checks.
  Rejected: an eval per criterion (cost, run-to-run variation) and nightly
  runs that do not block the merge (the bug ships first).
- **No skip path.** `/ship` never skips an `eval` row: when it cannot run
  one it stops, and the user fixes the setup. The user owns `/ship` and
  chose this (2026-12-03). Rejected: listing the rows under an "Evals not
  run" heading in the PR and merging anyway.
- **All 3 runs must pass.** Flaky means the prompt or the eval is unclear,
  which is the bug. Rejected: 2 of 3.
- **Date-gated rules.** Only specs dated 2026-12-04 or later need the table,
  so older specs stay valid and the 40 existing ones are not rewritten.
- **`/ship` adds `--no-publish` always.** The tool publishes its HTML report
  to claude.ai by default; eval transcripts can hold repository content.
- **No default cost ceiling.** Runs are already bounded by the case's
  `max_turns` and timeout; `CLAUDE_KIT_EVAL_MAX_USD` sets a hard ceiling for
  those who want one. (My call; the user decided only "core behaviour only".)
- **`--scaffold` is passed by `/ship`.** Scaffold scripts run as the user;
  they are allowed because the cases are the repository's own, reviewed by
  the spec gate and frozen.
- **This spec's test files are not frozen.** The test files in rows 1, 2
  and 4–8 are existing files; those the change edits are edited in Task 1,
  and the rest are only run; freezing them would block legitimate edits to unrelated tests in the
  same files. The eval case, the new evaluator, is frozen.
- **`/ship` passes `--ablation none`.** The threshold is about the plugin's
  behaviour, and the baseline arm would double the cost.
- **Eval fix attempts have their own counter of 3.** A red eval with green CI
  is a different failure from red CI; sharing one counter would stop runs
  that still have CI attempts left, and the message would say "CI is red"
  when it is not.
- **`/ship`'s own eval wiring is checked by its text before merge.** Row 5
  asserts the wording of `ship.md` and `eval-rows.md`; the skip rule, the
  separate counter and the stop lines are exercised for real only by row 9
  after merge, because a behaviour eval of them would be a full end-to-end
  `/ship` run, which "Behaviour evals" rules out.
- **This spec's own row 9 under today's plan gate.** The plan gate that
  reviews this spec's plan still has the old checks 1 and 8, which would
  push the `after merge` row 9 into `## Your checks` and stop `/ship` at
  step 8b on a check that needs 3 later runs. The plan therefore lists row 9
  in a note under its coverage map as "after merge, not checked by this
  plan", not in `## Your checks`.
- **Checks-first is a plan-gate rule, not a lint rule.** Whether Task 1
  creates "every check the rows name" needs reading the commands; the
  reviewer does that, as it already does for "each task writes a failing
  test".

## Success criteria

| # | Criterion | Check | Command | Pass | When |
|---|---|---|---|---|---|
| 1 | `L7-table` flags a missing table, a wrong column, an unknown check type, a non-manual row without a command, an `after merge` row without a trigger, and an `eval` row whose Pass is not `all runs pass (threshold 1.0)`; a valid table and a spec dated before 2026-12-04 in list format pass | test | `pytest tests/test_spec_lint.py -k "L7_table or L7_criterion"` | exit 0 | before merge |
| 2 | `L10-eval-row` flags a spec whose In list names `plugin/skills/x/SKILL.md` with no `before merge` eval row and no `No eval:` decision, and passes both remedies | test | `pytest tests/test_spec_lint.py -k L10` | exit 0 | before merge |
| 3 | The plan gate's reviewer flags a plan whose Task 1 does not write and run the checks, and does not flag one that does | eval | `claude plugin eval plugin --case "plan-gate-checks-first*" --no-publish --trust-plugin --scaffold --ablation none` | all runs pass (threshold 1.0) | before merge |
| 4 | Spec-gate check 5 and check 9 and plan-gate check 5 hold the new wording, and plan-gate checks 1, 5 and 8 hold the `after merge` exemption | test | `pytest tests/test_spec_gate_skill.py tests/test_plan_gate_skill.py` | exit 0 | before merge |
| 5 | `ship.md` step 5 points at `plugin/references/eval-rows.md`, which names `--no-publish`, `--trust-plugin`, `--ablation none`, `--scaffold`, `--output-dir`, `--report`, `CLAUDE_KIT_EVAL_MAX_USD`, the `Eval-passed:` ledger line and the skip rule, the `Stopped: eval rows below threshold after 3 fix attempts` and `Stopped: eval rows could not run` lines with the `no plugin root` and `threshold below 1.0 or fewer than 3 runs` reasons, and no "Evals not run" skip; the Stop rules hold the eval bullet; `plugin/references/pr-body.md` holds the **After-merge checks** heading; `.gitignore` holds `plugin/evals/results/`; `ship.md` stays under 20,000 characters | test | `pytest tests/test_ship_command.py tests/test_skill_size.py` | exit 0 | before merge |
| 6 | `lite/` has no `evals/` directory and the lint reference carries both new rules | test | `python scripts/build-lite.py --check` and `pytest tests/test_lite_build.py` | both exit 0 | before merge |
| 7 | The convention has the "Executable checks" and "Behaviour evals" sections; ADR 0062 and its index row exist; this spec and its plan lint clean | test | `python plugin/scripts/spec-lint.py docs/superpowers/specs/2026-12-03-executable-checks-design.md`, `python plugin/scripts/spec-lint.py docs/superpowers/plans/2026-12-03-executable-checks.md`, `grep -cE "^## (Executable checks|Behaviour evals)" plugin/conventions/spec-driven-development.md`, `grep -c "| # | Criterion | Check | Command | Pass | When |" plugin/conventions/spec-driven-development.md`, `ls knowledge/decisions/0062-executable-criteria-and-behaviour-evals.md` and `grep -c 0062 knowledge/decisions/README.md` | both lint runs exit 0; first grep prints 2; header grep prints 1 or more; ls exits 0; last grep prints 1 or more | before merge |
| 8 | Full suite and lint pass | test | `pytest` and `ruff check plugin tests scripts` and `ruff format --check plugin tests scripts` | all exit 0 | before merge |
| 9 | The next 3 specs written after the merge use the table, and `/ship` runs the `eval` rows of the next 3 specs that have one without a wiring stop | manual | Read the next 3 specs' Success criteria, and the `/ship` ledgers of the next 3 specs with a `before merge` `eval` row | 3 of 3 lint clean under `L7-table`; no ledger has a `Stopped: eval rows could not run` line; every `before merge` eval row has an `Eval-passed:` line, or a fix-loop attempt after exit 1 | after merge: after 3 /ship runs of specs with a `before merge` eval row |
