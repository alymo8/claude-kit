# ADR 0062: Success criteria are executable checks, written first, with behaviour evals for prompt changes

- **Status:** superseded by 0074 (was: accepted)
- **Date:** 2026-12-03

## Context

Building is cheap now; validation is the limit. The linter's `L7-criterion`
passes any backticked span, so a criterion can name a command that proves
nothing. The `- **Frozen:**` bullet, the one guard on the checks themselves, is
used by 4 of the 40 earlier specs. Work on prompts (skills, commands, hooks) is
checked only by the text it writes, never by what an agent does with it, so
features end with "first live run pending". Spec:
[2026-12-03-executable-checks-design.md](../../docs/superpowers/specs/2026-12-03-executable-checks-design.md).

## Decision

- `## Success criteria` is one table with the columns
  `| # | Criterion | Check | Command | Pass | When |` and six check types
  (`test`, `eval`, `measure`, `ui`, `judge`, `manual`). The rule is
  date-gated to specs dated 2026-12-04 or later (`L7-table`), so older specs
  stay valid.
- Checks are written first: the plan's Task 1 creates every `before merge`
  check and shows it failing (plan-gate check 5).
- A spec that changes a plugin skill, command or hook has at least one
  `before merge` `eval` row of its core behaviour, or a `No eval:` entry in
  `## Decisions` (`L10-eval-row`).
- Eval cases are frozen (spec-gate check 9).
- Behaviour evals use the built-in `claude plugin eval`, not a kit runner. All
  3 runs of a case must pass (threshold 1.0).
- `/ship` runs the `eval` rows before every push with `--no-publish`,
  `--trust-plugin`, `--scaffold` and `--ablation none`, with output outside the
  repository. It stops, with no skip path, when it cannot run one. Eval fix
  attempts have their own counter of 3. There is no default cost ceiling;
  `CLAUDE_KIT_EVAL_MAX_USD` opts in.

Rejected alternatives:

- A kit runner around headless `claude -p`: it would rebuild the sandbox,
  graders and reports that `claude plugin eval` already has.
- An eval per criterion: cost and run-to-run variation; only core behaviour
  gets an eval.
- Nightly runs that do not block the merge: the bug ships first.
- Passing at 2 of 3 runs: flaky means the prompt or the eval is unclear, which
  is the bug.
- Listing unrun evals in the PR and merging anyway: the user chose a hard
  stop.

## Consequences

- Behaviour evals need the `claude` CLI on `PATH`, whatever agent runs `/ship`.
- They cover plugins only.
- The case format may change between Claude Code versions; the eval row then
  fails to run. No pytest test runs the eval; `/ship` stops with
  `Stopped: eval rows could not run`.
- `after merge` rows wait for the follow-up ledger (spec #1); until then `/ship`
  lists them in the PR body.
